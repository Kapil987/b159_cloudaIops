# 02: ACL-filtered search

Diagrams for `02_acl_filtering.py`.

## Problem we are solving

A company puts HR notes (layoff plans, salary bands) and public notes (WiFi, vacation days) in one search index. Without a filter, a regular employee asking a question can get a confidential chunk back.
In this exercise you give each document an `acl` list in its payload, then write `search_as(principals)` so Qdrant itself only returns points whose `acl` overlaps the caller's principals.
You run the same search as a regular employee, as HR, and as an eng manager.
Done when: the employee sees only the 3 public documents, HR sees public plus HR documents, and the eng manager sees public plus the salary bands document.

## What each caller can see

```mermaid
flowchart TB
    Q["search_as(principals)"] --> F["Filter: must FieldCondition acl MatchAny principals"]
    F --> S["query_points with query_filter, limit top_k"]
    S --> R["Only points whose acl overlaps principals"]

    R --> E["principals public: docs 1, 2, 5"]
    R --> H["principals public, role:hr: docs 1, 2, 3, 4, 5, 6"]
    R --> M["principals public, role:eng-manager: docs 1, 2, 5, 6"]
```

`MatchAny` keeps a point if any one of its `acl` values is in the caller's list. Doc 3 has both `role:hr` and `role:exec`, so HR matches it through `role:hr`.

## Filter inside the search, not after

```mermaid
sequenceDiagram
    participant App as search_as
    participant Qdrant

    App->>Qdrant: query_points(query_filter=acl MatchAny principals, limit=top_k)
    Qdrant->>Qdrant: keep only allowed points, then rank by similarity
    Qdrant-->>App: up to top_k allowed points
    App->>App: build list of text and acl dicts
```

Because the filter runs inside Qdrant, `top_k` counts only allowed documents. Filtering in Python afterward could leave you with fewer results, or none, if the top hits were all restricted.
