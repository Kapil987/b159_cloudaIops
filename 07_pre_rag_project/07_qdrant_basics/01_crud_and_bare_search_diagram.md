# 01: Collection, upsert and bare search

Diagrams for `01_crud_and_bare_search.py`.

## Problem we are solving

A team wants to store document chunks in a vector database, but nobody on the team has used Qdrant before. They are not sure the basic loop (create, store, search) even works on their machine.
In this exercise you create a collection, upsert 6 documents with random 8-number vectors and a `text` payload, then run an unfiltered search and print the top 3.
Random vectors are used on purpose, so the ranking means nothing. Only the mechanics are being tested.
Done when: the script prints 3 points with id, score and text, and rerunning it works without an "already exists" error.

## Script flow

```mermaid
flowchart TB
    A["create_collection()"] --> B{"collection_exists?"}
    B -- yes --> C["delete_collection"]
    B -- no --> D["create_collection: size 8, COSINE"]
    C --> D
    D --> E["upsert_documents(): 6 PointStruct with fake_vector and payload text"]
    E --> F["bare_search(): query_points with a new random vector, limit 3, with_payload=True, no filter"]
    F --> G["print id, score, payload text"]
```

The delete-then-create step makes the script safe to rerun. The search has no filter, so any of the 6 points can come back.

## Client and Qdrant

```mermaid
sequenceDiagram
    participant Script
    participant Qdrant as Qdrant on port 6333

    Script->>Qdrant: collection_exists, delete if true
    Script->>Qdrant: create_collection (size 8, COSINE)
    Script->>Qdrant: upsert 6 points (id, vector, payload)
    Script->>Qdrant: query_points (random vector, limit 3)
    Qdrant-->>Script: 3 points with id, score, payload
```

The round trip upsert then search is the one thing this script proves. The scores are random, so do not read anything into the order.
