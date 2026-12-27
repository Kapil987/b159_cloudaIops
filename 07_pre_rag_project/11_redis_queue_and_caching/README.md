# 11 — Redis: Queue + Caching

Warm-up exercises for the two SEPARATE roles Redis plays in
`38_rag_selfhosted_stack` — not a generic "intro to Redis commands"
tour. Every exercise here mirrors a real decision made in that
project's `app/storage/queue.py`, `app/storage/cache.py`, and
`app/retrieval/rate_limiter.py`.

## What Redis is doing here (two unrelated jobs, one Redis instance)

1. **Ingestion queue** — `app/storage/queue.py` uses a **Redis Stream**
   with a **consumer group** (`XADD`/`XREADGROUP`/`XACK`) instead of a
   plain list (`LPUSH`/`BRPOP`) to replace SQS. `send_ingestion_message`
   / `poll_messages` / `delete_message` keep the exact same signatures
   the project's SQS-based version had — only the implementation
   underneath changed.
2. **Cache + shared rate-limit state** — `app/storage/cache.py` is a
   plain key+TTL helper (`GET`/`SET ... EX`), used generically for
   caching and as the backing store for `app/retrieval/rate_limiter.py`
   — a Redis-backed token-bucket-style limiter on Bedrock embedding
   calls.

## Why Streams instead of a plain list (queue)

A plain `LPUSH`/`BRPOP` list gives you a queue, but nothing else: once
a worker pops a message, it's gone — if that worker crashes mid-processing,
the message is lost forever, and there's no way to have five worker
replicas safely split the work without one worker's pop racing another's.

A Stream + consumer group gives you:
- **Multiple workers, no double-processing** — each consumer in a group
  gets a disjoint subset of messages, not a race to grab the same one.
- **An acknowledgment model** — a message stays in the group's Pending
  Entries List until a worker explicitly `XACK`s it. A worker that
  crashes before acking leaves its message reclaimable (via `XCLAIM`,
  not built in these exercises but structurally available) — the same
  "at-least-once delivery" guarantee SQS's visibility timeout gives you.

**Trade-off**: a Stream is genuinely more moving parts than a list —
you need a consumer group set up before you can read from it, and you
have to remember to ack, or messages pile up in the PEL forever.

## Why a cache at all (vs. nothing — recompute every time)

Two separate reasons cache.py exists, both real in the capstone:
- **Latency/cost**: skip recomputing something expensive you already
  computed recently.
- **Shared state across replicas**: `rate_limiter.py`'s whole reason
  for existing is that an in-process counter (a plain Python variable)
  would reset per-process — with multiple `api`/`worker` container
  replicas, each would have its OWN counter, and the real combined
  call rate to Bedrock could be N times the intended limit. Redis
  gives every replica the same shared counter.

**Trade-off**: a cache is a second source of truth that can go stale,
and a shared rate limit means every replica now depends on Redis being
up — Redis being down means embedding calls either fail closed or
silently bypass the limit, depending on how you write the failure path
(exercise 4 makes you decide).

## Skills these exercises build

- The specific reason Streams+consumer-groups exist vs. a plain list,
  demonstrated by breaking a plain-list queue with two consumers
- Building and acking against a Stream/consumer group directly
- A plain key+TTL cache, and reasoning about TTL choice
- A Redis-backed shared counter as a rate limiter — and what happens to
  every replica when the shared counter's backing store is unavailable

## Setup

This folder's `docker-compose.yml` runs `redis/redis-stack-server:7.4.0-v8`
— the exact image `38_rag_selfhosted_stack/docker-compose.yml` uses for
its own `redis` service (Redis Stack is a superset of plain Redis;
every command these exercises use is plain-Redis, so this is a safe
drop-in — you could equally use `redis:7.4.7-alpine` here and lose
nothing for these specific exercises):

```bash
cd 42_course_Sep/07_Observability_Evaluation_Authentication/11_redis_queue_and_caching
docker compose up -d
uv sync
```

Stop it when done: `docker compose down` (add `-v` to also delete data).

## Exercises

Work through these in order.

1. **`01_plain_list_queue_breaks.py`** — build the naive
   `LPUSH`/`BRPOP` queue, run it with two "workers," and watch a
   message get lost when one worker crashes mid-processing before
   finishing. This is the failure Streams exist to fix.
2. **`02_streams_consumer_group.py`** — the same scenario, rebuilt with
   `XADD`/`XGROUP CREATE`/`XREADGROUP`/`XACK`, mirroring
   `app/storage/queue.py`'s `send_ingestion_message`/`poll_messages`/
   `delete_message` exactly. Confirm the crashed-worker's message stays
   in the Pending Entries List (`XPENDING`) instead of disappearing.
3. **`03_cache_with_ttl.py`** — a plain `cache_get`/`cache_set` helper
   (identical shape to `app/storage/cache.py`), used to cache a slow
   fake "computation," with a deliberately short TTL so you can watch
   an entry expire and get recomputed.
4. **`04_shared_rate_limiter.py`** — the fixed-window Redis-backed rate
   limiter from `rate_limiter.py`, run from two separate Python
   processes simultaneously to prove the limit is shared across them
   (not per-process) — then simulate Redis being unreachable and decide
   what `acquire()` should do about it.

Solutions are in `SOLUTIONS.md`.

## Time estimate

60-90 minutes total across all four exercises.
