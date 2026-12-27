# Solutions — PostgreSQL Basics

Reference implementations for the TODOs in each exercise. Exercise files
stay TODO-driven for students; this file is for instructor/self-checking.

## Exercise 1 — `01_acl_arrays.py`

```python
def visible_documents(principals: list[str]) -> list[tuple[int, str, list[str]]]:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT doc_id, title, acl
                FROM documents_ex1
                WHERE acl && %s
                ORDER BY doc_id
                """,
                [principals],
            )
            return cur.fetchall()
```

Key point: `&&` is TRUE if the two arrays share at least one element —
psycopg adapts a Python `list[str]` to a Postgres `TEXT[]` automatically
when passed as a bound parameter, no manual casting needed.

## Exercise 2 — `02_fulltext_search.py`

Setup SQL (uncomment/add to `_SETUP_SQL`):

```sql
ALTER TABLE chunks_ex2 ADD COLUMN text_search tsvector
    GENERATED ALWAYS AS (to_tsvector('english', text)) STORED;

CREATE INDEX idx_chunks_ex2_text_search ON chunks_ex2 USING GIN (text_search);
```

Query:

```python
def keyword_search(query: str, top_k: int = 5) -> list[tuple[int, str, float]]:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT chunk_id, text, ts_rank(text_search, plainto_tsquery('english', %s)) AS rank
                FROM chunks_ex2
                WHERE text_search @@ plainto_tsquery('english', %s)
                ORDER BY rank DESC
                LIMIT %s
                """,
                [query, query, top_k],
            )
            return cur.fetchall()
```

Key point: the GENERATED column recomputes `text_search` automatically
on every INSERT — the setup script's `INSERT INTO chunks_ex2 (text) ...`
never touches `text_search` directly, yet it's populated regardless.

## Exercise 3 — `03_document_versioning.py`

Either approach is correct; DISTINCT ON is the more idiomatic Postgres
answer:

```python
def latest_versions() -> list[tuple[int, int, int, str, str]]:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT DISTINCT ON (doc_family_id) doc_id, doc_family_id, version_number, title, filename
                FROM documents_ex3
                ORDER BY doc_family_id, version_number DESC
                """
            )
            return cur.fetchall()
```

Key point: `DISTINCT ON (doc_family_id)` keeps only the FIRST row per
distinct `doc_family_id` value as encountered in sort order — which is
why `ORDER BY doc_family_id, version_number DESC` matters: it must sort
by the DISTINCT ON column first, then by whatever decides which row
"wins" (highest version_number) second.

## Exercise 4 — `04_combined_mini_rag_schema.py`

Setup SQL addition:

```sql
ALTER TABLE chunks_ex4 ADD COLUMN text_search tsvector
    GENERATED ALWAYS AS (to_tsvector('english', text)) STORED;

CREATE INDEX idx_chunks_ex4_text_search ON chunks_ex4 USING GIN (text_search);
```

Query:

```python
def search(query: str, principals: list[str], top_k: int = 10) -> list[tuple[int, str, float]]:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                WITH latest_docs AS (
                    SELECT DISTINCT ON (doc_family_id) doc_id
                    FROM documents_ex4
                    ORDER BY doc_family_id, version_number DESC
                )
                SELECT c.chunk_id, c.text,
                       ts_rank(c.text_search, plainto_tsquery('english', %s)) AS rank
                FROM chunks_ex4 c
                JOIN latest_docs ld ON c.doc_id = ld.doc_id
                WHERE c.acl && %s
                  AND c.text_search @@ plainto_tsquery('english', %s)
                ORDER BY rank DESC
                LIMIT %s
                """,
                [query, principals, query, top_k],
            )
            return cur.fetchall()
```

Key point: the `latest_docs` CTE runs once and the main query only ever
joins against `doc_id`s that survived it — so a chunk from a superseded
document version can never appear, regardless of how well it matches the
ACL or keyword filters. All three filters (version, ACL, keyword) are
combined in ONE query/round-trip, which is also why param order matters:
`[query, principals, query, top_k]` maps left-to-right onto the three
`%s` placeholders in the order they appear in the SQL text.
