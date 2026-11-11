import math
import threading
import time
from collections import deque

from fastapi import HTTPException, Request, Response, status

from backend.config import API_RATE_LIMIT_PER_MIN, AUTH_RATE_LIMIT_PER_MIN


def _get_client_ip(request: Request) -> str:
    """Resolve client IP address cleanly behind reverse proxies or direct connections."""
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        first_ip = forwarded_for.split(",")[0].strip()
        if first_ip:
            return first_ip

    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        return real_ip.strip()

    if request.client and request.client.host:
        return request.client.host
    return "unknown"


class SlidingWindowRateLimiter:
    """Thread-safe router-level sliding-window rate limiter dependency for FastAPI."""

    def __init__(
        self,
        max_requests: int,
        window_seconds: int = 60,
        scope_name: str = "api",
    ) -> None:
        self.max_requests = max(1, max_requests)
        self.window_seconds = max(1, window_seconds)
        self.scope_name = scope_name
        self._lock = threading.Lock()
        self._buckets: dict[str, deque[float]] = {}

    def reset(self) -> None:
        """Clear all recorded rate-limit buckets."""
        with self._lock:
            self._buckets.clear()

    async def __call__(self, request: Request, response: Response) -> None:
        client_ip = _get_client_ip(request)
        key = f"{self.scope_name}:{client_ip}"
        now = time.monotonic()
        cutoff = now - self.window_seconds

        with self._lock:
            bucket = self._buckets.get(key)
            if bucket is None:
                bucket = deque()
                self._buckets[key] = bucket

            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self.max_requests:
                retry_after = max(1, math.ceil(bucket[0] + self.window_seconds - now))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=(
                        f"Rate limit exceeded for {self.scope_name} routes "
                        f"({self.max_requests} requests per {self.window_seconds}s). "
                        f"Please retry in {retry_after}s."
                    ),
                    headers={
                        "Retry-After": str(retry_after),
                        "X-RateLimit-Limit": str(self.max_requests),
                        "X-RateLimit-Remaining": "0",
                        "X-RateLimit-Reset": str(retry_after),
                    },
                )

            bucket.append(now)
            remaining = max(0, self.max_requests - len(bucket))
            reset_seconds = max(1, math.ceil(bucket[0] + self.window_seconds - now))

        response.headers["X-RateLimit-Limit"] = str(self.max_requests)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(reset_seconds)


# Router-level rate limiters: 5 req/min for /api/auth, 100 req/min for all other routes
auth_rate_limiter = SlidingWindowRateLimiter(
    max_requests=AUTH_RATE_LIMIT_PER_MIN,
    window_seconds=60,
    scope_name="auth",
)

api_rate_limiter = SlidingWindowRateLimiter(
    max_requests=API_RATE_LIMIT_PER_MIN,
    window_seconds=60,
    scope_name="api",
)
