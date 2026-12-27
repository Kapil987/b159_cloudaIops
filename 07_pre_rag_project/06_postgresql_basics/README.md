# 06 — PostgreSQL Basics

Warm-up exercises for the specific Postgres patterns the
`38_rag_selfhosted_stack` capstone actually relies on: array-column ACLs,
generated-column full-text search, and family/version-based document
versioning. Not a generic "SQL tutorial" — every exercise mirrors a real
table/query from that project's `schema.sql`.

This folder is fully standalone — it does not depend on
`38_rag_selfhosted_stack`'s docker-compose stack or any other project
file. All you need is a local Postgres instance.

## What PostgreSQL is (in this stack)

A relational database — you define tables with typed columns and query
them with SQL. In the capstone, it stores structured metadata:
`users`, `documents`, `chunks`, `feedback`.

## Why a relational DB at all, when there's also a vector DB in the stack

The capstone also runs Qdrant (a vector database) for chunk embeddings.
Two databases, one stack — deliberately, because they own different
jobs:

- **Qdrant owns similarity.** Given a query embedding, "which chunks are
  semantically closest" is Qdrant's entire job, and it's built to do that
  one thing fast at scale (approximate nearest-neighbor search over
  millions of vectors). It has no real concept of "this document has 3
  versions" or "this row can only be seen by HR" as first-class,
  efficiently-queryable structure.
- **Postgres owns structure, integrity, and exact-match filtering.**
  Foreign keys (a chunk belongs to exactly one document, enforced by the
  DB itself, not application code), array-overlap ACL checks, exact
  keyword/full-text search, and "give me only the latest version of each
  document" are all things a relational DB is built for and a vector DB
  is not.

Why not put everything in one or the other:
- **Everything in Qdrant** — you'd lose relational integrity (nothing
  stops an orphaned chunk pointing at a deleted document), lose exact-
  match filtering performance (ACL/keyword filters on a vector DB are
  usually bolted-on metadata filters, not what the engine is optimized
  for), and lose transactional guarantees (e.g. "insert this document row
  and its first chunk atomically, or neither").
- **Everything in Postgres** (skip the vector DB, use `pgvector` or just
  brute-force distance in SQL) — this is actually a legitimate choice at
  small scale, and earlier projects in this course
  (`34_rag_quadrant`/`35_rag_with_pg1_richUI`) explore that tradeoff.
  Once you have millions of vectors, dedicated vector engines' indexing
  (HNSW etc.) meaningfully outperforms doing it inside a general-purpose
  relational DB.

The capstone's `chunks.chunk_id` (Postgres) IS the point ID in Qdrant —
same UUID, two databases, one join key. Neither database "wins"; they
share a key and each owns what it's actually good at.

## Setup

You need a local Postgres instance. This folder's `docker-compose.yml`
runs `postgres:18.4` — the exact version
`38_rag_selfhosted_stack/docker-compose.yml` pins, so what you practice
here matches what you'll run in the capstone:

```bash
cd 42_course_Sep/07_Observability_Evaluation_Authentication/06_postgresql_basics
docker compose up -d
```

(Already have Postgres installed natively, or prefer a one-off
container instead of Compose? Either works too — just point `.env`'s
`POSTGRES_DSN` at it instead.)

```bash
cp .env.example .env
# edit .env if your DSN differs from the default docker-compose.yml above
uv sync
```

Stop it when done: `docker compose down` (add `-v` to also delete the
data volume).

Each exercise creates its own tables (all `CREATE TABLE IF NOT EXISTS` /
`DROP TABLE IF EXISTS` — safe to rerun) and cleans up after itself, so
you don't need to run them in a fixed order against a shared schema,
though working through them 1 → 3 in order still makes the most sense
pedagogically.

## Exercises

1. **`01_acl_arrays.py`** — a tiny 2-table schema with a `TEXT[]` ACL
   column on a `documents` table. Practice the `&&` array-overlap
   operator to filter which documents a "user" with certain roles can
   see — the exact mechanism `app/retrieval/search.py` and
   `keyword_search.py` use for permission filtering.
2. **`02_fulltext_search.py`** — a `GENERATED ALWAYS AS ... STORED`
   `tsvector` column plus a GIN index on a small `chunks`-like table, and
   a keyword search query against it using `ts_rank`/`plainto_tsquery` —
   the same combination that powers the capstone's BM25-style keyword
   search without a separate search engine.
3. **`03_document_versioning.py`** — a `documents` table using the
   `doc_family_id` + `version_number` pattern: insert 2-3 "versions" of
   the same logical document, then write a query that returns only the
   latest version per family (no row ever gets overwritten or deleted).
4. **`04_combined_mini_rag_schema.py`** (capstone-shaped) — combine all
   three patterns into one small `documents` + `chunks` schema close to
   the capstone's real one: versioned documents, ACL-filtered chunks,
   full-text search — then write one query that does all three at once
   (latest version only, ACL-visible only, keyword match).

Each file has TODOs for the SQL/Python you write. Check your work
against `SOLUTIONS.md`.

## Time estimate

60-90 minutes total across all four exercises.
