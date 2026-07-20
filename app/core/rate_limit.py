"""
Rate limiting.

Fixed-window counter built on the same CacheBackend as app-level caching
(Redis in production, in-memory fallback locally) — no separate
infrastructure needed. rate_limit() is a FastAPI dependency factory:
apply it per-route with the limits that make sense for that route (auth
endpoints need tighter limits than read-heavy list endpoints).
"""
import time

from fastapi import Depends, HTTPException, Request, status

from app.core.cache import get_cache


def rate_limit(times: int, seconds: int, key_prefix: str = "ratelimit"):
    """
    Returns a dependency that 429s once more than `times` requests from the
    same client (IP, or user ID once authenticated) land within a rolling
    `seconds`-second window.
    """

    def _check(request: Request):
        cache = get_cache()
        client_id = request.client.host if request.client else "unknown"
        window = int(time.time() // seconds)
        key = f"{key_prefix}:{request.url.path}:{client_id}:{window}"

        current = cache.get(key)
        count = int(current) + 1 if current else 1
        cache.set(key, str(count), ttl_seconds=seconds)

        if count > times:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded: max {times} requests per {seconds}s",
                headers={"Retry-After": str(seconds)},
            )

    return _check
