"""
ROLE: merge step — combines search.py (dense) + keyword_search.py (BM25)
results into one ranked list. Called only by app.retrieval.hybrid.
"""


def reciprocal_rank_fusion(
    result_lists: list[list[dict]], k: int = 60, top_k: int = 15
) -> list[dict]:
    """
    Merges multiple ranked result lists (e.g. dense vector search + keyword
    search) by rank position rather than raw score, since cosine similarity
    and ts_rank aren't on comparable scales. Each chunk's RRF score is the
    sum of 1/(k + rank) across every list it appears in — chunks found by
    both searches naturally rank higher than chunks found by only one.
    """
    scores: dict[str, float] = {}
    chunks: dict[str, dict] = {}

    for results in result_lists:
        for rank, item in enumerate(results, start=1):
            chunk_id = item["chunk_id"]
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
            chunks.setdefault(chunk_id, item)

    ordered = sorted(scores.items(), key=lambda pair: pair[1], reverse=True)

    merged = []
    for chunk_id, score in ordered[:top_k]:
        item = dict(chunks[chunk_id])
        item["rrf_score"] = score
        merged.append(item)
    return merged
