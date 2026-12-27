# 04: Shared rate limiter in Redis

Diagrams for `04_shared_rate_limiter.py`.

## Problem we are solving

Several workers call the same embedding API, which allows only a fixed number of calls per window. If each worker counts its own calls in memory, two workers together send twice the allowed rate and the API starts rejecting requests.
In this exercise you write `acquire()` as a fixed-window counter in Redis: `INCRBY` on a key named for the current time window, with an expiry. The limit is 5 calls per 5 seconds, and the script makes 12 calls.
Done when: the calls print in batches of at most 5 per window. If you run two terminals at once, they share the same 5, not 5 each.

## acquire

```mermaid
flowchart TB
    A["acquire(cost)"] --> W["window = int(time / WINDOW_SECONDS)"]
    W --> K["key = demo_rate_limit:window"]
    K --> I["current = INCRBY key cost"]
    I --> F{"current == cost?"}
    F -->|yes| E["EXPIRE key, 2 x WINDOW_SECONDS"]
    F -->|no| L
    E --> L{"current <= MAX_CALLS_PER_WINDOW?"}
    L -->|yes| R["return, call allowed"]
    L -->|no| P["print over budget, sleep until next window"]
    P --> A
```

The first writer in a window sets the expiry, so old window keys clean themselves up. When over budget, the code waits for the next window and tries again.

## Two processes, one counter

```mermaid
sequenceDiagram
    participant P1 as Process 1
    participant P2 as Process 2
    participant Redis as Redis counter for this window

    P1->>Redis: INCRBY gives 1
    P2->>Redis: INCRBY gives 2
    P1->>Redis: INCRBY gives 3
    P2->>Redis: INCRBY gives 4
    P1->>Redis: INCRBY gives 5
    P2->>Redis: INCRBY gives 6
    Note over P2: 6 is over 5, sleeps until next window
```

Both processes increment the same key, so together they get 5 calls per window. A plain Python variable in each process would allow 10.
