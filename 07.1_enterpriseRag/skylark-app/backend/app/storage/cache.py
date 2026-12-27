"""
ROLE: plain Redis key+TTL cache helper. Used generically for caching
needs, and specifically as the shared backing store for the embedding
rate limiter (app/retrieval/rate_limiter.py) — a single Redis instance
means the rate limit is correctly shared across every api/worker
replica, not just within one process's memory.
"""
import redis

from app.config import settings

_client: redis.Redis | None = None


def get_redis() -> redis.Redis:
    global _client
    if _client is None:
        _client = redis.from_url(settings.REDIS_URL, decode_responses=True)
    return _client


def cache_get(key: str) -> str | None:
    return get_redis().get(key)


def cache_set(key: str, value: str, ttl_seconds: int) -> None:
    get_redis().set(key, value, ex=ttl_seconds)
