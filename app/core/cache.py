"""
Cache abstraction.

CacheBackend is provider-agnostic: RedisCacheBackend is the real
production path, InMemoryCacheBackend is a same-process dict used
automatically when Redis is unreachable (local dev without Redis
running, or a Redis outage) so the app degrades gracefully instead of
hard-failing on every cached read. get_cache() probes Redis once at
first use and sticks with whichever backend is reachable.

Cache-aside pattern throughout: services check cache, fall through to DB
on miss, populate cache, and explicitly invalidate on writes — there's no
automatic invalidation, so any new cached read needs an explicit
invalidate() call added at the corresponding write site.
"""
import json
import time
from abc import ABC, abstractmethod
from functools import lru_cache
from typing import Optional, Any

from app.core.config import settings


class CacheBackend(ABC):
    @abstractmethod
    def get(self, key: str) -> Optional[str]: ...

    @abstractmethod
    def set(self, key: str, value: str, ttl_seconds: int) -> None: ...

    @abstractmethod
    def delete(self, key: str) -> None: ...

    @abstractmethod
    def delete_prefix(self, prefix: str) -> None: ...


class InMemoryCacheBackend(CacheBackend):
    """Fallback used when Redis isn't reachable. Not shared across processes —
    fine for local dev/demo, NOT a substitute for Redis in a multi-worker
    production deployment."""

    def __init__(self):
        self._store: dict[str, tuple[str, float]] = {}  # key -> (value, expires_at)

    def get(self, key: str) -> Optional[str]:
        entry = self._store.get(key)
        if not entry:
            return None
        value, expires_at = entry
        if time.time() > expires_at:
            del self._store[key]
            return None
        return value

    def set(self, key: str, value: str, ttl_seconds: int) -> None:
        self._store[key] = (value, time.time() + ttl_seconds)

    def delete(self, key: str) -> None:
        self._store.pop(key, None)

    def delete_prefix(self, prefix: str) -> None:
        for key in [k for k in self._store if k.startswith(prefix)]:
            del self._store[key]


class RedisCacheBackend(CacheBackend):
    def __init__(self, client):
        self._client = client

    def get(self, key: str) -> Optional[str]:
        return self._client.get(key)

    def set(self, key: str, value: str, ttl_seconds: int) -> None:
        self._client.setex(key, ttl_seconds, value)

    def delete(self, key: str) -> None:
        self._client.delete(key)

    def delete_prefix(self, prefix: str) -> None:
        cursor = 0
        while True:
            cursor, keys = self._client.scan(cursor=cursor, match=f"{prefix}*")
            if keys:
                self._client.delete(*keys)
            if cursor == 0:
                break


@lru_cache
def get_cache() -> CacheBackend:
    try:
        import redis
        client = redis.from_url(settings.REDIS_URL, decode_responses=True, socket_connect_timeout=1)
        client.ping()
        return RedisCacheBackend(client)
    except Exception:
        return InMemoryCacheBackend()


class Cache:
    """Convenience wrapper: JSON-serializes values, namespaces keys by tenant."""

    def __init__(self, backend: CacheBackend = None):
        self.backend = backend or get_cache()

    def _key(self, tenant_id, namespace: str, key: str) -> str:
        return f"{tenant_id}:{namespace}:{key}"

    def get_json(self, tenant_id, namespace: str, key: str) -> Optional[Any]:
        raw = self.backend.get(self._key(tenant_id, namespace, key))
        return json.loads(raw) if raw is not None else None

    def set_json(self, tenant_id, namespace: str, key: str, value: Any, ttl_seconds: int = 60) -> None:
        self.backend.set(self._key(tenant_id, namespace, key), json.dumps(value, default=str), ttl_seconds)

    def invalidate_namespace(self, tenant_id, namespace: str) -> None:
        self.backend.delete_prefix(f"{tenant_id}:{namespace}:")
