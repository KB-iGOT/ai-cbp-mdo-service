import time
from .logger import logger


class APILoggingMiddleware:
    """
    Logs one line per HTTP request: client IP, method, path, HTTP version, status, latency.

    Pure ASGI middleware (not Starlette's BaseHTTPMiddleware): it wraps `send` to read the
    status code instead of buffering the response through extra tasks and memory streams,
    which keeps per-request overhead low on high-traffic endpoints.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        start_time = time.perf_counter()
        status_code = 500  # reported if the app fails before sending a response

        async def send_wrapper(message):
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            process_time = round((time.perf_counter() - start_time) * 1000, 2)
            client_ip = _client_ip(scope)
            message = (
                f"{client_ip} | "
                f"{scope['method']} | "
                f"{scope['path']} | "
                f"HTTP/{scope.get('http_version', 'unknown')} | "
                f"{status_code} | "
                f"{process_time}ms"
            )
            logger.info(message, extra={"client_ip": client_ip})


def _client_ip(scope) -> str:
    """Real client IP, honouring reverse-proxy headers (Nginx, Kong, AWS, Cloudflare)."""
    forwarded_for = real_ip = None
    for name, value in scope.get("headers", ()):
        if name == b"x-forwarded-for":
            forwarded_for = value
        elif name == b"x-real-ip":
            real_ip = value
    if forwarded_for:
        # x-forwarded-for can be a comma-separated list; the first one is the client
        return forwarded_for.decode("latin-1").split(",")[0].strip()
    if real_ip:
        return real_ip.decode("latin-1").strip()
    client = scope.get("client")
    return client[0] if client else "unknown"
