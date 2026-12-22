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

    def count(self, key: str, window_seconds: int) -> int:
        """Hits so far in the current window, without adding one."""
        ...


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

    def count(self, key: str, window_seconds: int) -> int:
        start, count = self._hits.get(key, (0.0, 0))
        return count if count and time.monotonic() - start < window_seconds else 0


class RedisRateLimiter:
    def __init__(self, client: redis.Redis) -> None:
        self._r = client

    def allow(self, key: str, limit: int, window_seconds: int) -> bool:
        name = f"rl:{key}"
        # SET NX EX creates the counter together with its expiry in one step, so a crash can never
        # leave a counter without an expiry (which would block that key for ever). INCR then keeps
        # the TTL and is atomic.
        self._r.set(name, 0, nx=True, ex=window_seconds)
        count = int(self._r.incr(name))
        return count <= limit

    def count(self, key: str, window_seconds: int) -> int:
        value = self._r.get(f"rl:{key}")
        return int(value) if isinstance(value, bytes | str) else 0


def build_rate_limiter(settings: Settings | None = None) -> RateLimiter:
    s = settings or get_settings()
    if s.rate_limit_backend == "redis":
        return RedisRateLimiter(redis.Redis.from_url(s.redis_url))
    return MemoryRateLimiter()
