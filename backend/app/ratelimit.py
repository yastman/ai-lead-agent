"""Lightweight in-memory rate limiting for the public lead endpoints.

The lead endpoints (`POST /leads`, `POST /leads/draft`) are reachable without an
API key (the draft path must be beacon-compatible), so they are an obvious spam /
DoS target. This middleware applies a per-client fixed-window limit without adding
any third-party dependency.

Note: state is per-process and in-memory — adequate for a single-instance MVP.
For multi-instance deployments move this to a shared store (e.g. Redis).
"""

from __future__ import annotations

import time
from collections import defaultdict, deque

import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

logger = structlog.get_logger(__name__)

_WINDOW_SECONDS = 60.0


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Fixed-window limiter applied only to POSTs on lead endpoints."""

    def __init__(self, app, limit_per_minute: int = 60) -> None:
        super().__init__(app)
        self._limit = limit_per_minute
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    @staticmethod
    def _is_limited_path(request: Request) -> bool:
        return request.method == "POST" and "/leads" in request.url.path

    async def dispatch(self, request: Request, call_next):
        if self._limit <= 0 or not self._is_limited_path(request):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        bucket = self._hits[client_ip]

        # Drop timestamps outside the current window.
        cutoff = now - _WINDOW_SECONDS
        while bucket and bucket[0] < cutoff:
            bucket.popleft()

        if len(bucket) >= self._limit:
            retry_after = max(1, int(_WINDOW_SECONDS - (now - bucket[0])))
            logger.warning("rate_limited", client_ip=client_ip, path=request.url.path)
            return JSONResponse(
                status_code=429,
                content={"detail": "Забагато запитів. Спробуйте трохи пізніше."},
                headers={"Retry-After": str(retry_after)},
            )

        bucket.append(now)
        return await call_next(request)
