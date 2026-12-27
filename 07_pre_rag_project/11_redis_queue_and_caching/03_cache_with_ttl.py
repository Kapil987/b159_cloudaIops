"""
Exercise 3: a plain key+TTL cache, identical shape to
app/storage/cache.py's cache_get/cache_set.

Run:
    uv run python 03_cache_with_ttl.py
"""
import time

import redis

r = redis.Redis(host="localhost", port=6379, decode_responses=True)


def cache_get(key: str) -> str | None:
    # TODO: return r.get(key)
    raise NotImplementedError


def cache_set(key: str, value: str, ttl_seconds: int) -> None:
    # TODO: r.set(key, value, ex=ttl_seconds)
    raise NotImplementedError


def slow_computation(n: int) -> str:
    """Stands in for something genuinely expensive -- a real LLM call,
    a heavy DB query, whatever. Sleeping is just how we make the cost
    visible in this exercise."""
    print(f"  (actually computing result for {n} -- this takes 2 seconds)")
    time.sleep(2)
    return f"result-for-{n}"


def get_with_cache(n: int) -> str:
    """TODO: cache_get() first. If it's a hit, print "cache hit" and
    return it immediately (no sleep). If it's a miss, call
    slow_computation(n), cache_set() the result with ttl_seconds=3,
    print "cache miss", and return it."""
    raise NotImplementedError


def main():
    print("First call (should be a miss):")
    print(get_with_cache(42))

    print("\nSecond call, immediately after (should be a hit):")
    print(get_with_cache(42))

    print("\nWaiting 4 seconds for the TTL to expire...")
    time.sleep(4)

    print("\nThird call, after TTL expiry (should be a miss again):")
    print(get_with_cache(42))


if __name__ == "__main__":
    main()


# --- Reflection questions ---
# 1. This exercise used ttl_seconds=3 to make expiry visible quickly.
#    What's the actual cost of picking a TTL that's too LONG for a real
#    use case (data goes stale, users see wrong info) versus too SHORT
#    (barely any cache benefit, most calls miss anyway)? How would you
#    even decide the right number for a real cache?
# 2. This cache has no eviction policy beyond TTL -- if you cached a
#    million different keys, Redis would just keep all of them until
#    each one's own TTL expired, potentially using a lot of memory.
#    What would you need to add if memory became a real constraint?
# 3. app/retrieval/rate_limiter.py (exercise 4) reuses this SAME
#    cache.py module for something that isn't really "caching" at all
#    -- a shared counter. Why does a key+TTL store work just as well
#    for "count how many things happened in this time window" as it
#    does for "remember an expensive result"?
