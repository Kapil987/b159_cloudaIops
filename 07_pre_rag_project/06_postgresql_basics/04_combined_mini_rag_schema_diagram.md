# 04: ACL, versioning and keyword search in one query

Diagrams for `04_combined_mini_rag_schema.py`.

## Problem we are solving

A real document search has to be right on three things at once. It must hide documents the user may not see, skip old versions, and match the user's keywords. Done in three separate steps in Python, one slip leaks data or returns outdated text.
In this exercise you build a small `documents` and `chunks` schema, add the generated search column and GIN index, and write one SQL query that applies all three filters together.
Done when: an `role:hr` user searching "vacation" gets only the v2 handbook chunk, a `public` user searching "vacation" gets nothing, and a `public` user searching "VPN" gets the onboarding chunk.

## Schema

```mermaid
erDiagram
    documents_ex4 ||--o{ chunks_ex4 : "has chunks"
    documents_ex4 {
        int doc_id PK
        int doc_family_id
        int version_number
        text filename
        text_array acl
    }
    chunks_ex4 {
        int chunk_id PK
        int doc_id FK
        text text
        text_array acl
        tsvector text_search
    }
```

`text_search` is the generated column from exercise 2 and needs the TODO in the setup SQL. Handbook v1 (doc 1) and v2 (doc 2) are in family 1, onboarding (doc 3) is in family 2.

## Query pipeline

```mermaid
flowchart TB
    D["documents_ex4"] --> L["CTE latest_docs: DISTINCT ON doc_family_id, highest version_number"]
    L --> J["JOIN chunks_ex4 on doc_id"]
    C["chunks_ex4"] --> J
    J --> A["Filter: c.acl && principals"]
    A --> K["Filter: text_search @@ plainto_tsquery"]
    K --> O["ORDER BY ts_rank DESC, LIMIT top_k"]
```

Parameters are `[query, principals, query, top_k]`, matching the order of the `%s` placeholders. The v1 handbook chunk is dropped by the join with `latest_docs`, not by the ACL, since `role:hr` can see both versions.
