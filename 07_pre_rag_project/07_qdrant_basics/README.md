# Qdrant Basics

**Target project this builds toward**: [`38_rag_selfhosted_stack`](../../../38_rag_selfhosted_stack)
— specifically `init_qdrant.py` (collection + payload index setup) and
`app/retrieval/vector_store.py` (`upsert_chunks`/`search_similar`, the
ACL-filtered similarity search used on every query). Every exercise here
is a smaller, isolated version of a pattern that project actually runs
in production.

## What it is

[Qdrant](https://qdrant.tech/) is a vector database: it stores vectors
(embeddings) plus a JSON "payload" per point, and answers "give me the
`top_k` vectors closest to this query vector" — optionally narrowed by a
filter on the payload, evaluated *as part of* the same search.

## Why this project uses a dedicated vector DB instead of...

**...storing embeddings in a Postgres column and computing cosine
similarity in Python?** You could do that for a few hundred rows. It
falls apart on two axes at once: (1) **speed** — a vector index (HNSW,
which Qdrant builds automatically) finds approximate nearest neighbors
in roughly log-time; scanning every row in Python and computing cosine
similarity by hand is O(n) per query and gets slow in the thousands-to-
millions of chunks range, and (2) **filtered search is a genuinely hard
combined problem** — "nearest neighbors AND payload matches X" isn't
just "filter first, then rank" or "rank first, then filter" (both of
those break down: filter-first loses the index's speed advantage,
rank-first can throw away every valid result before the filter ever
runs). Qdrant solves this as one operation.

**...pgvector (a Postgres extension that adds a vector type + index)?**
Legitimate alternative for many projects, and simpler operationally
(one fewer service). `38_rag_selfhosted_stack` chooses a standalone
Qdrant instance anyway to decouple the vector workload from Postgres's
relational workload, and because Qdrant's native filter/payload-index
API is more direct for this project's ACL-filtering requirement than
composing SQL `WHERE` clauses around a vector column. Either is
defensible — this exercise set is scoped to what the target project
actually does, not a bake-off.

## The core lesson: filtering INSIDE the search, not after it

The single most important pattern here is this shape, straight out of
`vector_store.py`'s `search_similar()`:

```python
Filter(must=[
    FieldCondition(key="status", match=MatchValue(value="active")),
    FieldCondition(key="acl", match=MatchAny(any=principals)),
])
```

This is a vector similarity search that is *also* hard-filtered by
payload — every point Qdrant considers for "nearest neighbor" must
already satisfy `status=active` AND have an `acl` value overlapping the
caller's `principals` list. That's the entire ACL-enforcement mechanism
in `38_rag_selfhosted_stack`: a user literally cannot receive a search
result their `acl` doesn't authorize, because the disallowed points
never enter the ranking in the first place.

## Skills these exercises build

- Qdrant CRUD mechanics: collections, points, payloads, `upsert`, bare
  vector search — isolated from embeddings so the mechanics are clear
  first.
- `FieldCondition` + `MatchValue` (exact match) vs. `MatchAny` (match
  if any of several values overlap) — and why ACL checks need the
  latter.
- Payload indexing (`create_payload_index`) and why indexing a field
  you filter on is what makes filtered search *fast*, not just possible.
- Recognizing the shared-ID pattern: the same UUID as a vector DB point
  ID and a relational DB primary key, joining two databases with no
  foreign key.

## Setup

Run a local, self-hosted Qdrant via this folder's `docker-compose.yml`
(no API key needed) — pinned to `v1.19.0`, the exact version
`38_rag_selfhosted_stack/docker-compose.yml` uses:

```bash
cd 42_course_Sep/07_Observability_Evaluation_Authentication/07_qdrant_basics
docker compose up -d
```

Then:

```bash
uv sync   # shared environment, see ../README.md
```

Stop it when done: `docker compose down` (add `-v` to also delete the
data volume).

Qdrant's REST dashboard is at http://localhost:6333/dashboard — handy
for eyeballing collections/points/payloads while you work through the
exercises.

## Exercises

Work through them in order — each builds on the last.

1. **`01_crud_and_bare_search.py`** — create a collection, upsert a
   handful of points (fake/random vectors — no embeddings API needed
   yet, so the CRUD mechanics are isolated from anything network-
   dependent), each with a plain text payload field. Run a bare
   similarity search with no filter.
2. **`02_acl_filtering.py`** — same points, now with an `acl` payload
   field. Practice `FieldCondition` + `MatchAny` to filter search
   results by a simulated user's roles — directly mirroring
   `vector_store.py`'s ACL pattern.
3. **`03_payload_indexing.py`** — add a payload index on `acl`, and
   measure/reason about why indexed filtering matters at scale even
   though the effect won't be visible on a 6-point toy collection.
4. **`04_shared_id_join.py`** — simulate the two-database join: a fake
   "Postgres" dict keyed by the same UUID as a Qdrant point ID, and
   write the search → hydrate flow `app/retrieval/search.py` actually
   uses (search Qdrant for IDs+scores, then look up full rows by that
   same ID elsewhere).

Solutions are in `SOLUTIONS.md`.
