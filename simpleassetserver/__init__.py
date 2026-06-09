"""Simple HTTP asset server with simulated CDN latency and bandwidth."""

from .handler import SimpleAssetServer
from .latency import BandwidthModel, TTFBModel
from .server import serve

__all__ = ["BandwidthModel", "SimpleAssetServer", "TTFBModel", "serve"]
__version__ = "0.2.0"
