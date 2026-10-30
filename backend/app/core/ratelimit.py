"""Fixed-window rate limiting. Keys never contain raw emails or IPs (hash them first)."""

import hashlib
import time
from typing import Protocol

import redis

from app.config import Settings, get_settings


def hashed(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:32]


class RateLimiter(Protocol):
    def allow(self, key: str, limit: int, window_seconds: int) -> bool: ...


class MemoryRateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, tuple[float, int]] = {}

    def allow(self, key: str, limit: int, window_seconds: int) -> bool:
        now = time.monotonic()
        start, count = self._hits.get(key, (now, 0))
        if now - start >= window_seconds:
            start, count = now, 0
        count += 1
        self._hits[key] = (start, count)
        return count <= limit


class RedisRateLimiter:
    def __init__(self, client: redis.Redis) -> None:
        self._r = client

    def allow(self, key: str, limit: int, window_seconds: int) -> bool:
        name = f"rl:{key}"
        count = int(self._r.incr(name))
        if count == 1:
            self._r.expire(name, window_seconds)
        return count <= limit


def build_rate_limiter(settings: Settings | None = None) -> RateLimiter:
    s = settings or get_settings()
    if s.rate_limit_backend == "redis":
        return RedisRateLimiter(redis.Redis.from_url(s.redis_url))
    return MemoryRateLimiter()
