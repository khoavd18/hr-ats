"""Loopback fixtures use high dynamic ports accepted by browser/Node fetch.

Windows may allocate a Fetch-blocked port such as 2049 when binding port zero.
Keep these synthetic servers in the high dynamic range instead; all transports
and production URL validation remain unchanged.
"""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from secrets import randbelow


def local_http_server(handler: type[BaseHTTPRequestHandler]) -> ThreadingHTTPServer:
    for _ in range(32):
        try:
            return ThreadingHTTPServer(("127.0.0.1", 49152 + randbelow(16384)), handler)
        except OSError:
            # Some high ports are occupied or reserved by Windows/Docker.
            continue
    raise RuntimeError("No safe loopback port available for the HTTP fixture") from None
