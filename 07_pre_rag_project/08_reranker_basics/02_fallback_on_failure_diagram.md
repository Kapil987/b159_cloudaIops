# 02: Fallback when the reranker fails

Diagrams for `02_fallback_on_failure.py`.

## Problem we are solving

The reranker is an outside service call. It can time out or get throttled. If that error reaches the user, a search that already found good candidates returns nothing.
In this exercise you write `rerank_with_fallback`, which calls a reranker function and, on any exception, returns the first `top_k` candidates with `rerank_score=None`.
Two tests check it: one with a reranker that always raises, one with a working reranker.
Done when: the script prints "Both tests passed", meaning the broken reranker did not crash anything and the working one was really used.

## Control flow

```mermaid
flowchart TB
    A["rerank_with_fallback(query, results, top_k, rerank_fn)"] --> B["try: rerank_fn(query, results, top_k)"]
    B -- ok --> C["return the reranked list"]
    B -- raises Exception --> D["copy results[:top_k]"]
    D --> E["set rerank_score = None on each"]
    E --> F["return unranked list"]
```

The fallback has the same shape as the reranking-off branch from exercise 1, so the caller cannot tell the two cases apart from the data alone.

## What the two tests check

```mermaid
sequenceDiagram
    participant Test
    participant Fn as rerank_with_fallback
    participant Flaky as flaky_rerank
    participant Good as working_rerank

    Test->>Fn: rerank_fn = flaky_rerank
    Fn->>Flaky: call
    Flaky-->>Fn: raises RuntimeError
    Fn-->>Test: 2 items, ids a and b, rerank_score None

    Test->>Fn: rerank_fn = working_rerank
    Fn->>Good: call
    Good-->>Fn: 2 items, rerank_score 1.0
    Fn-->>Test: same 2 items, rerank_score 1.0
```

The first test proves the error is swallowed and the original similarity order is kept. The second proves the fallback is not triggered when nothing fails.
