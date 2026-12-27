"""
Exercise 4: a Redis-backed shared rate limiter, matching
app/retrieval/rate_limiter.py's fixed-window counter exactly.

The whole point: run this file in TWO SEPARATE terminals/processes at
the same time, and confirm they share ONE limit (not one each) --
because the counter lives in Redis, not in either process's memory.

Run in two separate terminals, at roughly the same time:
    uv run python 04_shared_rate_limiter.py

Then, separately, work through the "Redis is unreachable" part below.
"""
import time

import redis

r = redis.Redis(host="localhost", port=6379, decode_responses=True)

MAX_CALLS_PER_WINDOW = 5  # deliberately small so you can hit the limit fast in a demo
WINDOW_SECONDS = 5


def acquire(cost: int = 1) -> None:
    """TODO: same logic as rate_limiter.py's acquire():
    1. window = int(time.time() // WINDOW_SECONDS)
    2. key = f"demo_rate_limit:{window}"
    3. current = r.incrby(key, cost)
    4. if current == cost: r.expire(key, WINDOW_SECONDS * 2)  # first writer this window sets expiry
    5. if current <= MAX_CALLS_PER_WINDOW: return  # under budget, done
    6. otherwise: print that you're over budget and sleep until the
       next window starts (time.sleep(WINDOW_SECONDS - (time.time() % WINDOW_SECONDS))),
       then loop back to step 1 and try again.
    """
    raise NotImplementedError


def simulated_embedding_call(call_number: int) -> None:
    acquire(cost=1)
    print(f"Call #{call_number}: allowed at {time.strftime('%H:%M:%S')}")


def main():
    for i in range(1, 13):
        simulated_embedding_call(i)


if __name__ == "__main__":
    main()


# --- Reflection questions ---
# 1. Run this in two terminals at the same time. If the limit were
#    per-process (a plain Python variable, no Redis) instead of shared
#    via Redis, how many total calls could BOTH processes together
#    make per window before either one throttled -- 5, or 10? Which
#    number did you actually observe with the Redis-backed version?
# 2. Now imagine Redis itself is down when acquire() is called (stop
#    the container: `docker compose stop redis`, then re-run this
#    script). What actually happens -- does your script crash, hang
#    forever, or something else? Is that the behavior you'd want in
#    production: should embedding calls FAIL closed (no Redis = no
#    calls allowed) or FAIL open (no Redis = skip the rate limit
#    entirely, most calls allowed)? Which does the current code do,
#    and do you agree with that choice?
# 3. This is a FIXED-window counter, not a true sliding window -- the
#    limiter's own docstring calls this out as "simpler and sufficient
#    here." Fixed windows have a known edge case: calls right at the
#    boundary between two windows can briefly allow up to 2x the
#    intended rate (e.g. 5 calls in the last second of window 1, plus
#    5 more in the first second of window 2 -- 10 calls in ~1 second
#    total). Why might that be an acceptable trade-off for a rate
#    limiter protecting an embedding API, when it might NOT be
#    acceptable for, say, a limiter protecting against a security
#    brute-force attack?
