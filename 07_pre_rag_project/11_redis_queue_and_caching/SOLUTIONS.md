# Solutions — Redis: Queue + Caching

## 01_plain_list_queue_breaks.py

```python
def send_message(doc_id: str, s3_key: str) -> None:
    r.lpush(QUEUE_KEY, json.dumps({"doc_id": doc_id, "s3_key": s3_key}))


def worker_that_crashes(should_crash: bool) -> None:
    result = r.brpop(QUEUE_KEY, timeout=5)
    if result is None:
        print("No message available.")
        return
    _key, raw_value = result
    body = json.loads(raw_value)
    if should_crash:
        raise RuntimeError(f"Simulated crash while processing {body}")
    print(f"Processed: {body}")
```

Queue length drops to 0 the instant `BRPOP` returns — before the
`RuntimeError` is even raised. The message was already removed from
Redis; the worker crashing afterward changes nothing about that. Two
concurrent `BRPOP` callers can never receive the same element — `BRPOP`
is atomic, guaranteed by Redis's single-threaded command execution.
What's missing compared to SQS/Streams: an explicit "done" signal
(`delete_message`/`XACK`) that only fires *after* successful
processing, decoupled from the read itself.

## 02_streams_consumer_group.py

```python
def ensure_group() -> None:
    global _group_created
    try:
        r.xgroup_create(STREAM_KEY, GROUP_NAME, id="0", mkstream=True)
    except redis.exceptions.ResponseError:
        pass  # BUSYGROUP — already exists
    _group_created = True


def send_message(doc_id: str, s3_key: str) -> None:
    ensure_group()
    r.xadd(STREAM_KEY, {"body": json.dumps({"doc_id": doc_id, "s3_key": s3_key})})


def poll_one_message(consumer_name: str) -> dict | None:
    ensure_group()
    response = r.xreadgroup(
        groupname=GROUP_NAME, consumername=consumer_name,
        streams={STREAM_KEY: ">"}, count=1, block=2000,
    )
    if not response:
        return None
    _stream_name, entries = response[0]
    entry_id, fields = entries[0]
    return {"body": json.loads(fields["body"]), "entry_id": entry_id}


def ack_message(entry_id: str) -> None:
    r.xack(STREAM_KEY, GROUP_NAME, entry_id)
```

`XPENDING` shows a nonzero count right after the "crash" (no ack
called) — proof the message is still sitting in the group's Pending
Entries List, recoverable, unlike exercise 1 where it was already
gone. `ensure_group()` guards every call (not just a one-time setup)
because a worker process can restart independently of whatever created
the stream first — if it assumed the group already existed and skipped
creating it, a fresh Redis instance or a worker started before anyone
else would crash on the first real call. Deciding when to `XCLAIM` a
pending message needs an idle-time check (`XPENDING` reports how long
each entry has been pending) — claim only after some threshold long
enough that a merely-slow-but-alive consumer wouldn't get its message
stolen out from under it.

## 03_cache_with_ttl.py

```python
def cache_get(key: str) -> str | None:
    return r.get(key)


def cache_set(key: str, value: str, ttl_seconds: int) -> None:
    r.set(key, value, ex=ttl_seconds)


def get_with_cache(n: int) -> str:
    key = f"slow_computation:{n}"
    cached = cache_get(key)
    if cached is not None:
        print("cache hit")
        return cached
    result = slow_computation(n)
    cache_set(key, result, ttl_seconds=3)
    print("cache miss")
    return result
```

Call 1: miss, ~2s delay. Call 2 (immediately after): hit, instant. Call
3 (after the 4s sleep, past the 3s TTL): miss again, ~2s delay. A TTL
that's too long risks serving stale data past the point it's still
true; too short means most calls miss anyway and you're barely gaining
anything over not caching at all — the right number depends entirely on
how fast the underlying data actually changes and how tolerant callers
are of staleness. A key+TTL store works equally well as "a shared
counter" because `INCRBY` + `EXPIRE` on a per-window key is exactly a
count *with automatic expiry* — the "cached value" being counted just
happens to be a number that resets itself, not a remembered computation.

## 04_shared_rate_limiter.py

```python
def acquire(cost: int = 1) -> None:
    while True:
        window = int(time.time() // WINDOW_SECONDS)
        key = f"demo_rate_limit:{window}"
        current = r.incrby(key, cost)
        if current == cost:
            r.expire(key, WINDOW_SECONDS * 2)
        if current <= MAX_CALLS_PER_WINDOW:
            return
        print(f"Over budget ({current}/{MAX_CALLS_PER_WINDOW}) — waiting for next window...")
        time.sleep(WINDOW_SECONDS - (time.time() % WINDOW_SECONDS))
```

Running two processes at once: with the shared Redis counter, BOTH
processes together are still capped at 5 calls per 5-second window
combined — not 5 each (10 total). A per-process in-memory counter would
have let each process independently think it had its own budget of 5,
for 10 real calls total in the same window — exactly the bug
`rate_limiter.py`'s docstring calls out as the reason it's Redis-backed
in the first place.

Stopping Redis and re-running: `r.incrby(...)` raises a
`redis.exceptions.ConnectionError` — the script crashes (fails
*closed*, no calls proceed) rather than silently skipping the limit.
Whether that's the right choice depends on what's worse for your
system: over-calling a paid embedding API when Redis hiccups (fail
open) vs. embedding requests backing up/failing entirely whenever Redis
is briefly unavailable (fail closed, what this code actually does).
Reasonable production code often wraps this in a try/except that fails
open with a logged warning, accepting a temporary lapse in rate
enforcement over a hard outage — but that's a deliberate choice to make
explicitly, not an accident.

A fixed window's boundary double-rate is tolerable for protecting a
paid API's throughput/cost — worst case, you briefly pay for ~2x calls
for a few seconds, not a security failure. It would NOT be acceptable
for something like login-attempt throttling, where an attacker could
exploit the exact same boundary gap to get twice as many guesses as
intended right at a window edge — there, you'd want a true sliding
window or token bucket instead.
