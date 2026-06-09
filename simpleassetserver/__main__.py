"""Command-line entry point: parse args, build models, hand off to serve()."""

import argparse
import os
import re
from functools import partial

from .handler import SimpleAssetServer
from .latency import BandwidthModel, TTFBModel
from .server import serve

# Matches things like "500kbps", "1.5Mbps", "4MB/s", "2GB/s".
# Lowercase 'b' = bits, uppercase 'B' = bytes. Base 1000.
_BANDWIDTH_RE = re.compile(
    r"^\s*([\d.]+)\s*([kKmMgG]?)([bB])(?:p|/)[sS]\s*$"
)
_PREFIX_MULTIPLIER = {
    "": 1,
    "k": 1_000, "K": 1_000,
    "m": 1_000_000, "M": 1_000_000,
    "g": 1_000_000_000, "G": 1_000_000_000,
}


def parse_bandwidth(spec: str) -> float:
    """Convert a bandwidth string into bytes per second.

    Accepts:
      * Bare numbers          -> bytes per second  (e.g. "8000")
      * Bit-based suffixes    -> "500kbps", "1.5Mbps", "2Gbps"
      * Byte-based suffixes   -> "100KB/s", "4MB/s"

    A value of 0 (or "0") disables throttling.
    """
    if spec is None or spec == "":
        return 0.0
    try:
        value = float(spec)
        if value < 0:
            raise argparse.ArgumentTypeError(
                f"bandwidth must be >= 0, got {spec!r}"
            )
        return value
    except ValueError:
        pass

    match = _BANDWIDTH_RE.match(spec)
    if not match:
        raise argparse.ArgumentTypeError(
            f"invalid bandwidth {spec!r}; "
            "expected e.g. '500kbps', '4MB/s', or a bare number of bytes/sec"
        )
    number, prefix, unit = match.groups()
    multiplier = _PREFIX_MULTIPLIER[prefix]
    bytes_per_sec = float(number) * multiplier
    if unit == "b":  # bits -> bytes
        bytes_per_sec /= 8
    return bytes_per_sec


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="simpleassetserver",
        description=(
            "HTTP file server that simulates CDN-like latency and bandwidth "
            "for client-side responsiveness testing."
        ),
    )
    parser.add_argument(
        "--bind", "-b", metavar="ADDRESS",
        help=(
            "bind address [default: all interfaces]"
            "use ::1 for ipv6 interface"
            "use 127.0.0.1 for ipv4 interface"
            "use localhost for ipv4 and/or ipv6 interface"
        ),
    )
    parser.add_argument(
        "--directory", "-d", default=os.getcwd(),
        help="directory to serve [default: cwd]",
    )
    parser.add_argument(
        "port", default=7500, type=int, nargs="?",
        help="port to listen on [default: 7500]",
    )
    parser.add_argument(
        "--ttfb", type=float, default=0.0, metavar="MS",
        help=(
            "mean time-to-first-byte in milliseconds. Each request samples "
            "from a clipped gaussian with stdev = 20%% of the mean. "
            "[default: 0, no delay]"
        ),
    )
    parser.add_argument(
        "--bandwidth", type=parse_bandwidth, default=0.0, metavar="RATE",
        help=(
            "throttle output to RATE. Examples: '500kbps', '4MB/s', '8000' "
            "(bytes/sec). 0 = unlimited. [default: 0]"
        ),
    )
    parser.add_argument(
        "--block", action="append", default=[], metavar="PATH",
        dest="blocked_paths",
        help=(
            "always return a 403 for this path. Can be used multiple times to simulate more paths"
            "(e.g. --block /a.js --block /b.css)."
        ),
    )
    parser.add_argument(
        "--missing", action="append", default=[], metavar="PATH",
        dest="missing_paths",
        help=(
            "always return 404 for this path. Can be used multiple times to simulate more paths"
            "(e.g. --missing /a.js --missing /b.css)."
        ),
    )
    parser.add_argument(
        "--missing-rate", type=float, default=0.0, metavar="PERCENT",
        help=(
            "percentage of requests that randomly return a 404 (0–100). "
            "[default: 0, disabled]"
        ),
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)

    handler = partial(
        SimpleAssetServer,
        directory=args.directory,
        ttfb_model=TTFBModel(args.ttfb),
        bandwidth_model=BandwidthModel(args.bandwidth),
        blocked_paths=set(args.blocked_paths),
        missing_paths=set(args.missing_paths),
        missing_rate=args.missing_rate,
    )

    try:
        serve(handler, port=args.port, bind=args.bind)
    except OSError as os_error:
        import errno
        if os_error.errno == errno.EADDRINUSE:
            print("Port already in use. Please choose a different port or try again later.")
            print("e.g. > simpleassetserver PORT [...]")
            exit(1)
        if os_error.errno == errno.EADDRNOTAVAIL:
            print("Cant bind to that interface. Please check the address and try again.")
            print("e.g. > simpleassetserver --bind valid_address")
            exit(1)
        else:
            #todo keep adding to this list as it comes up
            raise


if __name__ == "__main__":
    main()
