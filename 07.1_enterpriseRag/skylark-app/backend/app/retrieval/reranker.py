"""
ROLE: final re-scoring step, run AFTER hybrid_search(). Toggleable via
settings.RERANK_ENABLED:
  - off (default): the RRF-merged candidates are returned as-is, just
    truncated to top_k — no reranking model call at all.
  - on: re-scores the candidate pool with a Bedrock rerank model, called
    directly via boto3 (NOT through Bifrost — Bedrock's rerank API isn't
    a chat/embeddings completion, so it doesn't map onto Bifrost's
    OpenAI-compatible proxy shape). Same direct-boto3 pattern already
    used for Bedrock Guardrails in app/guardrails/bedrock.py.
"""
import boto3

from app.config import settings

_client = boto3.client("bedrock-agent-runtime", region_name=settings.AWS_REGION)


def _bedrock_rerank(query: str, results: list[dict], top_k: int) -> list[dict]:
    text_sources = [
        {"type": "INLINE", "inlineDocumentSource": {"type": "TEXT", "textDocument": {"text": r["text"]}}}
        for r in results
    ]
    response = _client.rerank(
        queries=[{"type": "TEXT", "textQuery": {"text": query}}],
        sources=text_sources,
        rerankingConfiguration={
            "type": "BEDROCK_RERANKING_MODEL",
            "bedrockRerankingConfiguration": {
                "modelConfiguration": {"modelArn": settings.BEDROCK_RERANK_MODEL_ARN},
                "numberOfResults": top_k,
            },
        },
    )

    ordered = []
    for item in response.get("results", []):
        r = dict(results[item["index"]])
        r["rerank_score"] = item["relevanceScore"]
        ordered.append(r)
    return ordered


def rerank(query: str, results: list[dict], top_k: int = 3) -> list[dict]:
    """Re-ranks `results` (from hybrid_search()) against the query and
    keeps the top_k most relevant — or, if RERANK_ENABLED is false,
    simply returns the first top_k candidates unchanged (no model call).
    Falls back to the unranked order on any Bedrock failure so a broken
    reranker never blocks an answer."""
    if not results:
        return []

    if not settings.RERANK_ENABLED:
        top = [dict(r) for r in results[:top_k]]
        for r in top:
            r["rerank_score"] = None
        return top

    try:
        return _bedrock_rerank(query, results, top_k)
    except Exception:
        top = [dict(r) for r in results[:top_k]]
        for r in top:
            r["rerank_score"] = None
        return top
