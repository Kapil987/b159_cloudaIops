"""
ROLE: token-bucket rate limiter for Bedrock embedding calls (via
Bifrost), backed by Redis rather than in-process memory — so the limit
is correctly shared across every api/worker replica once horizontally
scaled, not just within one process. Wraps embed_query/embed_texts in
app/retrieval/embedding.py.

Implementation: a fixed-window counter (simpler and sufficient here than
a true sliding-window token bucket) — INCR a per-window key, block until
the window rolls over once the limit is hit.
"""
import time

from app.storage.cache import get_redis

_MAX_CALLS_PER_WINDOW = 20
_WINDOW_SECONDS = 1


def acquire(cost: int = 1) -> None:
    """Blocks (sleeping) until `cost` embedding-call slots are available
    in the current window. cost > 1 for batch calls (embed_texts) that
    should count as more than a single request against the limit."""
    r = get_redis()
    while True:
        window = int(time.time() // _WINDOW_SECONDS)
        key = f"embed_rate_limit:{window}"
        current = r.incrby(key, cost)
        if current == cost:
            # First writer this window — set the key to expire so it
            # doesn't accumulate forever if the window is never reused.
            r.expire(key, _WINDOW_SECONDS * 2)
        if current <= _MAX_CALLS_PER_WINDOW:
            return
        # Over budget this window — back off until the next window starts.
        time.sleep(_WINDOW_SECONDS - (time.time() % _WINDOW_SECONDS))
