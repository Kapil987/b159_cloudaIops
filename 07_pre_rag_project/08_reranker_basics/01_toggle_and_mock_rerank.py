"""
Exercise 1: the RERANK_ENABLED toggle + a mocked reranker.

Mirrors app/retrieval/reranker.py's rerank(): a plain if/else (no class
hierarchy) that either returns the first top_k candidates unchanged, or
re-scores them with a reranking model. Here the "model" is a keyword-
overlap heuristic instead of a real Bedrock call -- it's a stand-in for
"a model that actually reads the query and the document together",
which is the property that makes reranking useful.

The candidates below already carry a `similarity` score, standing in
for what a real vector search would have returned -- and it's
DELIBERATELY wrong: the top-ranked-by-similarity document is stuffed
with query words but doesn't answer the question; the actually-correct
document ranks lower because it phrases the answer without repeating
the query's exact wording.

Run:
    python 01_toggle_and_mock_rerank.py
"""
QUERY = "How many vacation days do employees get per year?"

# Pretend this is what hybrid_search() returned, already sorted by
# vector similarity (highest first). Note doc "b" ranks #1 despite not
# answering the question -- it just repeats query vocabulary a lot.
CANDIDATES = [
    {
        "id": "a",
        "text": "Full-time staff receive twenty paid days off annually, prorated for part-timers.",
        "similarity": 0.71,
    },
    {
        "id": "b",
        "text": "Employees asking about employees' per-year employee vacation days should check the employee portal.",
        "similarity": 0.89,  # highest similarity, but doesn't actually answer the question
    },
    {
        "id": "c",
        "text": "The office kitchen is restocked every Monday.",
        "similarity": 0.33,
    },
]


def mock_rerank_score(query: str, text: str) -> float:
    """A crude stand-in for a real reranker: counts how many of the
    query's significant words also appear in the text, as a fraction
    of the query's word count. A real reranker (e.g. Bedrock's
    amazon.rerank-v1) reads the query and document jointly and produces
    a learned relevance score -- this heuristic is a teaching stand-in,
    not a good reranker. It's deliberately simple so the mechanics of
    "rerank changes the ordering" are visible without needing a model.
    """
    # TODO: lowercase both strings, split query into words, and return
    # (number of query words found in text) / (number of query words).
    # Stopwords like "how"/"many"/"per" will match trivially -- that's
    # fine for this toy heuristic, don't bother filtering them.
    raise NotImplementedError


def mock_rerank(query: str, results: list[dict], top_k: int) -> list[dict]:
    """Re-scores `results` with mock_rerank_score, sorts descending,
    keeps the top_k, and sets rerank_score on each -- same output shape
    as reranker.py's _bedrock_rerank()."""
    # TODO: for each result, compute mock_rerank_score(query, result["text"]),
    # store it under a NEW key "rerank_score" on a COPY of the dict
    # (don't mutate CANDIDATES in place), sort descending by that score,
    # and return the top_k.
    raise NotImplementedError


def maybe_rerank(query: str, results: list[dict], top_k: int, enabled: bool) -> list[dict]:
    """
    Mirrors reranker.py's rerank(): the RERANK_ENABLED toggle as a
    plain if/else, no class hierarchy.
      - enabled=False: results[:top_k], unchanged, rerank_score=None
        on every result (so downstream code can always check this
        field regardless of which branch ran).
      - enabled=True: mock_rerank(...) result.
    """
    # TODO: implement both branches described above.
    raise NotImplementedError


if __name__ == "__main__":
    print("--- RERANK_ENABLED=False (top_k=2, by similarity only) ---")
    for r in maybe_rerank(QUERY, CANDIDATES, top_k=2, enabled=False):
        print(r["id"], r["text"][:50], "rerank_score=", r["rerank_score"])

    print("\n--- RERANK_ENABLED=True (top_k=2, mock rerank) ---")
    for r in maybe_rerank(QUERY, CANDIDATES, top_k=2, enabled=True):
        print(r["id"], r["text"][:50], "rerank_score=", r["rerank_score"])


# --- Reflection questions ---
# 1. Doc "b" wins on similarity but loses on rerank. In your own words,
#    what kind of text specifically fools a similarity-only ranking --
#    and why would a real embedding model be susceptible to the same
#    trick, not just this toy heuristic?
# 2. rerank_score is set to None in the disabled branch instead of the
#    key being omitted entirely. Why does that matter for code
#    downstream that does `if result["rerank_score"] is not None`?
# 3. What's the cost of adding a reranking step to every query --
#    where does that latency actually come from (think about what
#    stage 1 vs stage 2 of retrieval are each optimized for), and when
#    might skipping it be the right call?
