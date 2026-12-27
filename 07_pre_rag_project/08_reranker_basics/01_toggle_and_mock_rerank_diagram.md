# 01: RERANK_ENABLED toggle and a mock reranker

Diagrams for `01_toggle_and_mock_rerank.py`.

## Problem we are solving

An employee asks "How many vacation days do employees get per year?". Vector search ranks a document that just repeats the query words first. The document that actually says "twenty paid days off" ranks second.
In this exercise you write a simple keyword-overlap score as a stand-in for a real reranker, a `mock_rerank` that re-sorts candidates, and a `maybe_rerank` that switches reranking on or off with a plain if/else.
You run it with the toggle off and on, keeping the top 2.
Done when: with reranking off, docs b then a come back with `rerank_score=None`. With it on, the order and scores change based on the keyword score.

## The toggle

```mermaid
flowchart TB
    A["maybe_rerank(query, results, top_k, enabled)"] --> B{"enabled?"}
    B -- False --> C["results[:top_k], rerank_score = None on each"]
    B -- True --> D["mock_rerank(query, results, top_k)"]
    D --> E["for each result: copy dict, rerank_score = mock_rerank_score"]
    E --> F["sort descending by rerank_score"]
    F --> G["keep top_k"]
```

The off branch still sets `rerank_score` to `None`, so later code can always read that field. The on branch works on copies, so `CANDIDATES` is never changed.

## The scoring rule

```mermaid
flowchart LR
    Q["Query words, lowercased"] --> M["Count query words found in the text"]
    T["Document text, lowercased"] --> M
    M --> S["score = matches / number of query words"]
```

This is a teaching heuristic, not a good reranker. Its score is fully determined by shared words, and a real model would read the query and document together instead.
