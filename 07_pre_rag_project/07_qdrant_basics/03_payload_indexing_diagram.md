# 03: Payload indexing

Diagrams for `03_payload_indexing.py`.

## Problem we are solving

A search with an ACL filter works fine on a test set of a few documents. At a million chunks it gets slow, because Qdrant has to check the payload of many points to apply the filter.
In this exercise you build two identical 6-point collections, one without a payload index and one with a KEYWORD index on `acl`, then print the collection info for both.
You will not see a speed difference at this size. The point is to see where Qdrant reports the index and to reason about what happens at scale.
Done when: the no-index collection shows an empty payload schema and the indexed one lists `acl` as a keyword field.

## Script flow

```mermaid
flowchart TB
    A["build_without_index()"] --> A1["recreate qdrant_basics_ex3_no_index"]
    A1 --> A2["_seed: 6 points, acl public or role:hr"]
    B["build_with_index()"] --> B1["recreate qdrant_basics_ex3_with_index"]
    B1 --> B2["_seed: same 6 points"]
    B2 --> B3["create_payload_index on acl, KEYWORD"]
    A2 --> R["report(): get_collection and print payload_schema"]
    B3 --> R
```

Both collections hold the same data. The only difference is the one `create_payload_index` call, which is what `init_qdrant.py` does for `acl` and `status`.

## Filtered query with and without an index

```mermaid
flowchart LR
    Q["Filtered search on acl"] --> N{"Payload index on acl?"}
    N -- no --> S1["Check the payload of each point"]
    N -- yes --> S2["Look up matching points directly in the index"]
    S1 --> Same["Same results"]
    S2 --> Same
```

Results are identical. The cost is what changes: without the index, work per query grows with the number of points.
