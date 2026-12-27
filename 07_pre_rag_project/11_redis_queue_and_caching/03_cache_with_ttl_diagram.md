# 03: Cache with a TTL

Diagrams for `03_cache_with_ttl.py`.

## Problem we are solving

An app makes the same slow call again and again, such as an LLM request or a heavy query. Each repeat costs time and money and gives the same answer. Caching it forever is no better, since the data goes stale.
In this exercise you write `cache_get` and `cache_set` on top of Redis `GET` and `SET ... EX`, and wrap a 2-second fake computation with them using a 3-second TTL.
Done when: the first call is a miss and takes about 2 seconds, the second is an instant hit, and a call after waiting 4 seconds is a miss again.

## get_with_cache

```mermaid
flowchart TB
    A["get_with_cache(n)"] --> B["cache_get(key)"]
    B --> C{"value found?"}
    C -->|yes| H["print cache hit, return value"]
    C -->|no| S["slow_computation(n), sleeps 2 seconds"]
    S --> W["cache_set with ttl_seconds 3"]
    W --> M["print cache miss, return value"]
```

A hit skips the slow work completely.

## Timeline of the three calls

```mermaid
sequenceDiagram
    participant Main as main()
    participant Cache as Redis key with TTL 3s

    Main->>Cache: call 1, GET finds nothing
    Main->>Main: compute 2s, SET with EX 3
    Main->>Cache: call 2, GET finds value
    Note over Main,Cache: sleep 4 seconds, key expires
    Main->>Cache: call 3, GET finds nothing
    Main->>Main: compute 2s again, SET again
```

Redis removes the key itself when the TTL runs out. The code never deletes anything.
