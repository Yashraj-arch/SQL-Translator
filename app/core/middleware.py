"""HTTP security middleware: headers, HTTPS enforcement, and sliding-window rate limiting."""

from collections import defaultdict, deque
from threading import Lock
import time
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import Settings
from app.core.audit_logger import log_security_event


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach defensive HTTP security headers to every response."""

    def __init__(self, app, settings: Settings) -> None:
        super().__init__(app)
        self._settings = settings

    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'self'"
        )
        proto = request.headers.get("x-forwarded-proto", request.url.scheme).lower()
        if self._settings.enforce_https or proto == "https":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response


class HTTPSRequiredMiddleware(BaseHTTPMiddleware):
    """Reject non-HTTPS API calls when enforce_https=True (or APP_ENV=production)."""

    def __init__(self, app, settings: Settings) -> None:
        super().__init__(app)
        self._settings = settings

    async def dispatch(self, request: Request, call_next) -> Response:
        enforce = self._settings.enforce_https or self._settings.app_env == "production"
        if enforce and request.url.path != "/health":
            proto = request.headers.get("x-forwarded-proto", request.url.scheme).lower()
            if proto != "https":
                client_ip = request.client.host if request.client else "unknown"
                log_security_event(
                    event_type="HTTPS_REQUIRED",
                    client_ip=client_ip,
                    path=request.url.path,
                    detail="Rejected plain HTTP request while HTTPS enforcement is active.",
                )
                return JSONResponse(
                    status_code=403,
                    content={"detail": "HTTPS is required.", "error_type": "HTTPSRequired"},
                )
        return await call_next(request)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Thread-safe in-memory sliding-window rate limiter keyed by client IP."""

    def __init__(self, app, settings: Settings) -> None:
        super().__init__(app)
        self._limit = settings.rate_limit_requests
        self._window = settings.rate_limit_window_seconds
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def reset(self) -> None:
        """Clear rate-limit buckets (used by tests)."""
        with self._lock:
            self._buckets.clear()

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path == "/health":
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        cutoff = now - self._window

        with self._lock:
            bucket = self._buckets[client_ip]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self._limit:
                retry_after = max(1, int(bucket[0] + self._window - now) + 1)
                log_security_event(
                    event_type="RATE_LIMIT_EXCEEDED",
                    client_ip=client_ip,
                    path=request.url.path,
                    detail=f"Exceeded {self._limit} requests per {self._window}s window.",
                )
                return JSONResponse(
                    status_code=429,
                    headers={"Retry-After": str(retry_after)},
                    content={
                        "detail": "Rate limit exceeded. Slow down and retry shortly.",
                        "error_type": "RateLimitExceeded",
                    },
                )

            bucket.append(now)
            remaining = max(0, self._limit - len(bucket))

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self._limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        return response
