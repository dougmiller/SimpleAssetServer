"""Network condition simulators for the asset server.

These models are deliberately small and side-effect-free so they can be
unit-tested without spinning up a socket. The handler composes them.
"""

import time
from collections.abc import Iterator
from random import gauss
from typing import IO


class TTFBModel:
    """Time-to-first-byte simulator using a clipped gaussian distribution.

    The mean is the configured TTFB in milliseconds; the standard deviation
    defaults to 20% of the mean. Negative samples are clipped to zero so the
    sleep call never raises.
    """

    def __init__(self, mean_ms: float, stdev_frac: float = 0.2) -> None:
        if mean_ms < 0:
            raise ValueError(f"mean_ms must be >= 0, got {mean_ms}")
        if stdev_frac < 0:
            raise ValueError(f"stdev_frac must be >= 0, got {stdev_frac}")
        self.mean_ms = float(mean_ms)
        self.stdev_ms = float(mean_ms) * stdev_frac

    def sample_seconds(self) -> float:
        """Draw a single delay sample and return it in seconds."""
        if self.mean_ms <= 0:
            return 0.0
        delay_ms = max(0.0, gauss(self.mean_ms, self.stdev_ms))
        return delay_ms / 1000.0

    def sleep(self) -> None:
        """Block for one sampled delay."""
        delay = self.sample_seconds()
        if delay > 0:
            time.sleep(delay)


class BandwidthModel:
    """Throttle byte output to a target throughput.

    Reads `chunk_size` bytes at a time from a file-like object and yields
    each chunk along with the seconds the caller should sleep *after*
    writing it. A small gaussian jitter is added to each pause to break up
    perfectly periodic timing. `bytes_per_sec <= 0` disables throttling
    entirely (the file is yielded as a single chunk with zero pause).
    """

    DEFAULT_CHUNK_SIZE = 8192

    def __init__(
        self,
        bytes_per_sec: float,
        chunk_size: int = DEFAULT_CHUNK_SIZE,
        jitter_frac: float = 0.1,
    ) -> None:
        if bytes_per_sec < 0:
            raise ValueError(f"bytes_per_sec must be >= 0, got {bytes_per_sec}")
        if chunk_size <= 0:
            raise ValueError(f"chunk_size must be > 0, got {chunk_size}")
        if jitter_frac < 0:
            raise ValueError(f"jitter_frac must be >= 0, got {jitter_frac}")
        self.bytes_per_sec = float(bytes_per_sec)
        self.chunk_size = chunk_size
        self.jitter_frac = jitter_frac

    @property
    def throttled(self) -> bool:
        return self.bytes_per_sec > 0

    def chunks(self, fp: IO[bytes]) -> Iterator[tuple[bytes, float]]:
        """Yield (chunk, post_write_sleep_seconds) until `fp` is exhausted."""
        if not self.throttled:
            data = fp.read()
            if data:
                yield data, 0.0
            return

        while True:
            data = fp.read(self.chunk_size)
            if not data:
                return
            base = len(data) / self.bytes_per_sec
            jitter = gauss(0.0, base * self.jitter_frac) if self.jitter_frac else 0.0
            yield data, max(0.0, base + jitter)
