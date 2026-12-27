"""
Exercise 2 — generated tsvector column + GIN index for keyword search.

Scenario: dense embeddings (in a vector DB) miss exact keyword/code
matches sometimes (e.g. an exact error code, an acronym). The capstone's
`chunks` table adds a GENERATED column that Postgres keeps automatically
in sync with the raw text on every insert/update, then indexes it with
GIN for fast keyword search — no separate search engine (Elasticsearch,
etc.) needed for this. This exercise reproduces exactly that.

Run:
    uv run python 02_fulltext_search.py
"""
from db import get_connection

_SETUP_SQL = """
DROP TABLE IF EXISTS chunks_ex2;

CREATE TABLE chunks_ex2 (
    chunk_id SERIAL PRIMARY KEY,
    text     TEXT NOT NULL
);

-- TODO: add a GENERATED column named text_search, type tsvector, that
-- automatically stays in sync with `text`:
--
--   ALTER TABLE chunks_ex2 ADD COLUMN text_search tsvector
--       GENERATED ALWAYS AS (to_tsvector('english', text)) STORED;
--
-- Then create a GIN index on it so search is actually fast:
--
--   CREATE INDEX idx_chunks_ex2_text_search ON chunks_ex2 USING GIN (text_search);
"""

_SAMPLE_CHUNKS = [
    "Our vacation policy grants 20 paid days off per year, accrued monthly.",
    "The onboarding checklist includes setting up your laptop and VPN access.",
    "Employees may carry over up to 5 unused vacation days into the next year.",
    "The expense reimbursement process requires a manager's approval before submission.",
    "VPN access is provisioned automatically once your laptop is enrolled in MDM.",
]


def setup() -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(_SETUP_SQL)
            for text in _SAMPLE_CHUNKS:
                cur.execute("INSERT INTO chunks_ex2 (text) VALUES (%s)", [text])
        conn.commit()


def keyword_search(query: str, top_k: int = 5) -> list[tuple[int, str, float]]:
    """Returns (chunk_id, text, rank) for chunks matching `query`,
    ranked best-first.

    TODO: write the query using plainto_tsquery() and ts_rank(), same
    shape as app/retrieval/keyword_search.py in the capstone:

      SELECT chunk_id, text, ts_rank(text_search, plainto_tsquery('english', %s)) AS rank
      FROM chunks_ex2
      WHERE text_search @@ plainto_tsquery('english', %s)
      ORDER BY rank DESC
      LIMIT %s

    Note `query` needs to be passed TWICE as a parameter (once for the
    rank calculation, once for the WHERE filter) plus `top_k` — so your
    params list/tuple should be [query, query, top_k].
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            # TODO: cur.execute(...) then return cur.fetchall()
            raise NotImplementedError("fill in the query above")


if __name__ == "__main__":
    setup()

    print("--- Searching for 'vacation days' ---")
    for row in keyword_search("vacation days"):
        print(row)

    print("\n--- Searching for 'VPN laptop' ---")
    for row in keyword_search("VPN laptop"):
        print(row)

    # Expected: 'vacation days' should surface both vacation-policy chunks
    # (ranked by relevance), NOT the onboarding/expense/VPN chunks. 'VPN
    # laptop' should surface both chunks mentioning VPN/laptop setup.


# --- Reflection ---------------------------------------------------------
# 1. `text_search` is declared GENERATED ALWAYS AS ... STORED, meaning
#    Postgres recomputes it automatically whenever `text` changes. What
#    would you have to do differently in your ingestion code if this
#    were a regular (non-generated) tsvector column you filled in
#    yourself instead — and what bug becomes possible that the generated
#    column makes impossible?
# 2. `plainto_tsquery` treats your query as plain keywords (no boolean
#    operators). What kind of question would this keyword search
#    completely fail to answer that a dense embedding search (semantic
#    similarity, no exact keyword required) would still get right — and
#    vice versa, what would keyword search catch that embeddings might
#    miss?
# 3. The GIN index exists purely for the `@@` match, but ts_rank still
#    has to score every match. If this table had 10 million rows instead
#    of 5, would the GIN index alone be enough to keep this query fast,
#    or does something else (LIMIT, the WHERE filter running before rank
#    sort) matter just as much?
