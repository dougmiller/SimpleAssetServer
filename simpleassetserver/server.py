"""Server launcher. Renamed from the stdlib `test()` to avoid pytest collection."""

import socket
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def _get_best_family(host: str | None, port: int) -> tuple[int, tuple]:
    infos = socket.getaddrinfo(
        host,
        port,
        type=socket.SOCK_STREAM,
        flags=socket.AI_PASSIVE,
    )
    family, _socktype, _proto, _canonname, sockaddr = next(iter(infos))
    return family, sockaddr


def serve(
    handler_class: type[BaseHTTPRequestHandler] | object,
    *,
    server_class: type[ThreadingHTTPServer] = ThreadingHTTPServer,
    protocol: str = "HTTP/1.1",
    port: int = 8000,
    bind: str | None = None,
) -> None:
    """Run the HTTP server until KeyboardInterrupt.

    `handler_class` may be a real handler class or a `functools.partial`
    around one (the usual way to inject extra constructor kwargs into
    `BaseHTTPRequestHandler` subclasses).
    """
    server_class.address_family, addr = _get_best_family(bind, port)
    handler_class.protocol_version = protocol  # type: ignore[attr-defined]

    with server_class(addr, handler_class) as httpd:
        host, port = httpd.socket.getsockname()[:2]
        url_host = f"[{host}]" if ":" in host else host
        print(f"Serving HTTP on {host} port {port} (http://{url_host}:{port}/) ...")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nKeyboard interrupt received, exiting.")
            sys.exit(0)
