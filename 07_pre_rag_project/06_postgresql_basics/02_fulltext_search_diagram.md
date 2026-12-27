# 02: Full-text search with a generated column and GIN index

Diagrams for `02_fulltext_search.py`.

## Problem we are solving

Someone searches for an exact word like "VPN" or an error code, and meaning-based (embedding) search misses it. Running a separate search engine just for this is a lot of extra work.
In this exercise you add a generated `text_search` column and a GIN index to a normal Postgres table, then write a ranked keyword query with `plainto_tsquery` and `ts_rank`.
Done when: searching "vacation days" returns the two vacation chunks, best match first, and "VPN laptop" returns the two chunks about VPN and laptop setup.

## Setup: the column stays in sync by itself

```mermaid
flowchart LR
    I["INSERT a row with text"] --> C["chunks_ex2.text"]
    C -->|"GENERATED ALWAYS AS to_tsvector, STORED"| TS["text_search tsvector"]
    TS --> G["GIN index idx_chunks_ex2_text_search"]
```

Postgres recomputes `text_search` whenever `text` changes, so you never fill it by hand. The ALTER TABLE and CREATE INDEX are the TODO in the setup SQL.

## Search query

```mermaid
sequenceDiagram
    participant Py as keyword_search
    participant PG as Postgres

    Py->>PG: params query, query, top_k
    PG->>PG: WHERE text_search @@ plainto_tsquery (uses GIN index)
    PG->>PG: ts_rank scores each match
    PG-->>Py: chunk_id, text, rank ordered by rank DESC, LIMIT top_k
```

The query is passed twice, once for the `WHERE` match and once for the rank.
