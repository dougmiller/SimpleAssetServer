"""HTTP request handler that applies simulated network conditions."""

import random
import time
from http.server import SimpleHTTPRequestHandler

from .latency import BandwidthModel, TTFBModel


class SimpleAssetServer(SimpleHTTPRequestHandler):
    """`SimpleHTTPRequestHandler` with tunable TTFB and bandwidth simulation.

    Latency behaviour is delegated to two pluggable models so the handler
    itself stays small. Pass models in via `partial(...)` when registering
    the handler with the server, e.g.::

        partial(SimpleAssetServer,
                directory=...,
                ttfb_model=TTFBModel(120),
                bandwidth_model=BandwidthModel(500_000),
                error_rate=5.0)
    """

    def __init__(
        self,
        *args,
        ttfb_model: TTFBModel | None = None,
        bandwidth_model: BandwidthModel | None = None,
        blocked_paths: set[str] | None = None,
        missing_paths: set[str] | None = None,
        missing_rate: float = 0.0,
        **kwargs,
    ) -> None:
        self.ttfb_model = ttfb_model or TTFBModel(0)
        self.bandwidth_model = bandwidth_model or BandwidthModel(0)
        self.blocked_paths = blocked_paths or set()
        self.missing_paths = missing_paths or set()
        self.missing_rate = missing_rate
        super().__init__(*args, **kwargs)

    def do_GET(self) -> None:
        """Serve a GET request with the configured latency profile."""
        if self.path in self.blocked_paths:
            self.send_error(403, "Deliberate 403")
            return

        if self.path in self.missing_paths:
            self.send_error(404, "Deliberate 404")
            return

        if self.missing_rate > 0 and random.random() * 100 < self.missing_rate:
            self.send_error(404, "Random 404")
            return

        self.ttfb_model.sleep()

        f = self.send_head()
        if f is None:
            return
        try:
            for chunk, sleep_for in self.bandwidth_model.chunks(f):
                self.wfile.write(chunk)
                if sleep_for > 0:
                    time.sleep(sleep_for)
        finally:
            f.close()
