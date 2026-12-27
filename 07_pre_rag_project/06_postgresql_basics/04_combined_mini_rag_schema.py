"""
Exercise 4 (capstone-shaped) — combine ACLs + full-text search +
versioning into one small schema close to the real one.

This is the exercise that most directly rehearses `38_rag_selfhosted_stack
/schema.sql`. Two tables:

    documents (doc_id PK, doc_family_id + version_number for versioning,
               acl TEXT[])
    chunks    (chunk_id PK, doc_id FK, text, acl TEXT[],
               text_search tsvector GENERATED ALWAYS AS (...) STORED)

Then ONE query that does all three things the capstone's real hybrid
retrieval needs simultaneously:
  1. only search chunks belonging to the LATEST version of each document family
  2. only chunks whose acl overlaps the querying user's principals
  3. only chunks matching a keyword search query

Run:
    uv run python 04_combined_mini_rag_schema.py
"""
from db import get_connection

_SETUP_SQL = """
DROP TABLE IF EXISTS chunks_ex4;
DROP TABLE IF EXISTS documents_ex4;

CREATE TABLE documents_ex4 (
    doc_id          SERIAL PRIMARY KEY,
    doc_family_id   INT NOT NULL,
    version_number  INT NOT NULL,
    filename        TEXT NOT NULL,
    acl             TEXT[] NOT NULL
);

CREATE TABLE chunks_ex4 (
    chunk_id  SERIAL PRIMARY KEY,
    doc_id    INT NOT NULL REFERENCES documents_ex4(doc_id),
    text      TEXT NOT NULL,
    acl       TEXT[] NOT NULL
);

-- TODO: add the generated tsvector column + GIN index, same as exercise 2:
--   ALTER TABLE chunks_ex4 ADD COLUMN text_search tsvector
--       GENERATED ALWAYS AS (to_tsvector('english', text)) STORED;
--   CREATE INDEX idx_chunks_ex4_text_search ON chunks_ex4 USING GIN (text_search);

-- Handbook family: v1 (superseded) and v2 (current), both role:hr-visible.
INSERT INTO documents_ex4 (doc_family_id, version_number, filename, acl) VALUES
    (1, 1, 'handbook_v1.pdf', ARRAY['role:hr']),
    (1, 2, 'handbook_v2.pdf', ARRAY['role:hr']);

-- Public onboarding doc, single version.
INSERT INTO documents_ex4 (doc_family_id, version_number, filename, acl) VALUES
    (2, 1, 'onboarding.pdf', ARRAY['public']);

-- Chunks. Note: doc_id 1 = handbook v1 (OLD), doc_id 2 = handbook v2 (CURRENT).
INSERT INTO chunks_ex4 (doc_id, text, acl) VALUES
    (1, 'Vacation policy: 15 days per year, no carryover.', ARRAY['role:hr']),
    (2, 'Vacation policy: 20 days per year, 5 days carryover allowed.', ARRAY['role:hr']),
    (3, 'Welcome! Your onboarding includes VPN and laptop setup.', ARRAY['public']);
"""


def setup() -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(_SETUP_SQL)
        conn.commit()


def search(query: str, principals: list[str], top_k: int = 10) -> list[tuple[int, str, float]]:
    """Returns (chunk_id, text, rank), searching only chunks that are:
      - ACL-visible to `principals` (chunk-level AND document-level ACL —
        for simplicity here, just check the chunk's own acl, mirroring
        keyword_search.py's chunk-only check in the capstone)
      - from the LATEST version_number in their document's family
      - matching `query` via full-text search

    TODO: this is the hardest query in this folder — build it in pieces:

    1. A CTE (or subquery) that finds the latest doc_id per family:
         WITH latest_docs AS (
             SELECT DISTINCT ON (doc_family_id) doc_id
             FROM documents_ex4
             ORDER BY doc_family_id, version_number DESC
         )
    2. Join chunks_ex4 to it on doc_id, so only chunks from a "latest" doc_id survive:
         SELECT c.chunk_id, c.text,
                ts_rank(c.text_search, plainto_tsquery('english', %s)) AS rank
         FROM chunks_ex4 c
         JOIN latest_docs ld ON c.doc_id = ld.doc_id
    3. Add the ACL filter and the full-text WHERE clause:
         WHERE c.acl && %s
           AND c.text_search @@ plainto_tsquery('english', %s)
    4. ORDER BY rank DESC LIMIT %s

    Params order will be [query, principals, query, top_k] — trace through
    where each %s lands above to get this right.
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            # TODO: cur.execute(...) then return cur.fetchall()
            raise NotImplementedError("fill in the query above")


if __name__ == "__main__":
    setup()

    print("--- role:hr user searching 'vacation' ---")
    for row in search("vacation", principals=["role:hr"]):
        print(row)
    # Expected: ONLY the v2 handbook chunk ("20 days... carryover"),
    # never the v1 chunk ("15 days, no carryover") even though it also
    # matches 'vacation' keyword-wise — it's excluded by the
    # latest-version filter, not the ACL filter (role:hr can see both).

    print("\n--- public user searching 'vacation' ---")
    for row in search("vacation", principals=["public"]):
        print(row)
    # Expected: no rows — a public user has no ACL overlap with either
    # handbook chunk, even the current version.

    print("\n--- public user searching 'onboarding VPN' ---")
    for row in search("VPN", principals=["public"]):
        print(row)
    # Expected: the onboarding chunk.


# --- Reflection ---------------------------------------------------------
# 1. This query combines three independent filters (version, ACL,
#    keyword match) in one WHERE clause. What's the risk of writing three
#    SEPARATE queries and combining the results in Python instead — where
#    could that go wrong for a security-sensitive filter like ACL, versus
#    combining it all in one SQL statement?
# 2. If a document family had 50 versions instead of 2, would the
#    `DISTINCT ON` / latest-version subquery still be cheap, or would you
#    want an index to help it? What column(s) would that index need to
#    cover?
# 3. Real chunks in the capstone ALSO carry their own acl (not just
#    inherited from their document) — chunk-level, not just document-
#    level. Why might a chunk need a DIFFERENT acl than the document it
#    came from? (hint: think about a document with mixed-sensitivity
#    sections, e.g. a general policy doc with one salary-band table
#    embedded partway through.)
