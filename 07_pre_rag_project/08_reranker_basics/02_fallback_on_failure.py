"""
Exercise 2: defensive fallback -- a broken reranker must not break
retrieval.

Mirrors reranker.py's rerank(): the real Bedrock call is wrapped in a
try/except that falls back to the unranked results on ANY failure.
Here we simulate that failure directly by making the mock reranker
raise an exception, then prove the pipeline survives it.

Run:
    python 02_fallback_on_failure.py
"""
QUERY = "How many vacation days do employees get per year?"

CANDIDATES = [
    {"id": "a", "text": "Full-time staff receive twenty paid days off annually.", "similarity": 0.71},
    {"id": "b", "text": "Employees asking about employee vacation days should check the portal.", "similarity": 0.89},
    {"id": "c", "text": "The office kitchen is restocked every Monday.", "similarity": 0.33},
]


def flaky_rerank(query: str, results: list[dict], top_k: int) -> list[dict]:
    """Stands in for a real reranker call that can fail -- a network
    timeout, a throttled Bedrock call, a malformed response, etc.
    Always raises, to force the fallback path deterministically."""
    raise RuntimeError("simulated reranker outage (e.g. Bedrock throttling / timeout)")


def rerank_with_fallback(query: str, results: list[dict], top_k: int, rerank_fn) -> list[dict]:
    """
    Calls rerank_fn(query, results, top_k). On ANY exception, falls
    back to results[:top_k] with rerank_score=None on each -- the
    exact same fallback shape as the RERANK_ENABLED=False branch, so a
    caller downstream can't tell "reranking was off" apart from
    "reranking was on but failed" just by looking at the shape of the
    result.

    rerank_fn is passed in (instead of hardcoded) so this function can
    be tested with both a working reranker and flaky_rerank below,
    without editing this function itself.
    """
    # TODO: try calling rerank_fn(query, results, top_k) and returning
    # its result. On any Exception, fall back to a top_k slice of
    # `results` with rerank_score=None set on each (copy the dicts,
    # don't mutate `results`). Do NOT let the exception propagate.
    raise NotImplementedError


def working_rerank(query: str, results: list[dict], top_k: int) -> list[dict]:
    """A reranker that works -- just returns results unchanged with a
    fake nonzero score, so test_fallback_does_not_change_shape can
    compare shapes between the working and broken paths."""
    top = [dict(r) for r in results[:top_k]]
    for r in top:
        r["rerank_score"] = 1.0
    return top


def test_fallback_survives_exception() -> None:
    """Calling rerank_with_fallback with a reranker that ALWAYS raises
    must not raise -- it must return a usable, unranked top_k instead."""
    # TODO: call rerank_with_fallback(QUERY, CANDIDATES, top_k=2,
    # rerank_fn=flaky_rerank) and assert:
    #   - it returned a list of length 2 (didn't raise, didn't return
    #     nothing)
    #   - every result has rerank_score is None (fell back, didn't
    #     silently invent scores)
    #   - the ids match CANDIDATES[:2] (order fell back to original
    #     similarity order, not something arbitrary)
    raise NotImplementedError


def test_working_path_still_reranks() -> None:
    """Sanity check the OTHER direction: when rerank_fn doesn't raise,
    rerank_with_fallback must actually use its result, not silently
    fall back anyway."""
    # TODO: call rerank_with_fallback(QUERY, CANDIDATES, top_k=2,
    # rerank_fn=working_rerank) and assert every result's rerank_score
    # == 1.0 (proves the working path's output was used, not discarded).
    raise NotImplementedError


if __name__ == "__main__":
    test_fallback_survives_exception()
    test_working_path_still_reranks()
    print("Both tests passed: a broken reranker degrades gracefully, "
          "a working one is actually used.")


# --- Reflection questions ---
# 1. Why does the reranker fall back to unranked results on failure
#    instead of raising an error up to the user? What would happen to
#    the RAG answer's usefulness if it instead returned zero results
#    on a rerank failure?
# 2. rerank_with_fallback catches a bare `Exception`, not a specific
#    error type (like a boto3 ClientError for throttling). What's the
#    risk of catching too broadly here -- what kind of bug could this
#    accidentally hide instead of a genuine "reranker unavailable"
#    situation?
# 3. This fallback is silent -- nothing here logs or alerts when it
#    triggers. If reranking silently fell back to unranked results for
#    every query for a week because of a misconfigured ARN, how would
#    anyone notice? What would you add to make that failure visible
#    without making it fatal?
