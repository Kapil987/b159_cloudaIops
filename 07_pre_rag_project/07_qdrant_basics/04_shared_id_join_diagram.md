# 04: Shared-ID join between Qdrant and Postgres

Diagrams for `04_shared_id_join.py`.

## Problem we are solving

A RAG system keeps vectors in Qdrant and the full chunk rows (text, source, and so on) in Postgres. Someone has to connect the two, and there is no foreign key between different databases.
In this exercise you create 5 chunks, each with one UUID used as both the Qdrant point id and the key in a dict that stands in for Postgres. Qdrant gets only the vector plus `acl` and `status`, never the text.
Then `search_and_hydrate()` asks Qdrant for the nearest ids and looks those ids up in the dict to get full rows.
Done when: the script prints 3 dicts with `text` and `source`, even though Qdrant never stored the text.

## Seeding two stores with one id

```mermaid
flowchart TB
    T["5 texts"] --> I["chunk_id = uuid4 per text"]
    I --> Q["Qdrant upsert: id=chunk_id, fake vector, payload acl public, status active"]
    I --> P["FAKE_POSTGRES[chunk_id] = chunk_id, text, source handbook.txt"]
```

Each write goes to a different store, and the only thing linking them is the same `chunk_id`.

## Search and hydrate

```mermaid
sequenceDiagram
    participant App as search_and_hydrate
    participant Qdrant
    participant PG as FAKE_POSTGRES

    App->>Qdrant: query_points(query_vector, top_k)
    Qdrant-->>App: chunk_ids and scores
    App->>PG: look up each chunk_id
    PG-->>App: full rows (text, source)
    App->>App: attach score, sort by score descending
    App-->>App: return list of dicts
```

In the real project the lookup is one SQL query, `WHERE chunk_id = ANY(...)`. The join happens in application code, so nothing stops the two stores from drifting apart.
