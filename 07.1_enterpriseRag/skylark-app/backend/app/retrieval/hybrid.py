"""
ROLE: entry point for hybrid retrieval — the function everything else calls
(streamlit_app.py, app/agents/nodes/retriever.py, test scripts).

Pipeline: search.py (dense) + keyword_search.py (BM25) -> fusion.py (RRF
merge) -> caller passes the result to reranker.py for the final (optional)
rerank pass.
"""
from app.retrieval.search import search
from app.retrieval.keyword_search import keyword_search
from app.retrieval.fusion import reciprocal_rank_fusion


def hybrid_search(query: str, principals: list[str] | None = None, top_k: int = 15) -> list[dict]:
    """Dense (vector) + keyword (BM25-style) search, merged via Reciprocal Rank
    Fusion. Feed the result into app.retrieval.reranker.rerank() for the final
    (toggleable) rerank pass."""
    dense_results = search(query, principals=principals, top_k=top_k)
    keyword_results = keyword_search(query, principals=principals, top_k=top_k)
    return reciprocal_rank_fusion([dense_results, keyword_results], top_k=top_k)
