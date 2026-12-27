from app.observability import tracer
from app.agents.state import AgentState
from app.retrieval.hybrid import hybrid_search
from app.retrieval.reranker import rerank

CANDIDATE_POOL_SIZE = 15
FINAL_TOP_K = 3


def retriever_node(state: AgentState) -> dict:
    query = state["query"]
    principals = state["principals"]

    with tracer.span(
        "agent_retriever", input_query=query, input_principals=principals
    ) as span:
        candidates = hybrid_search(query, principals=principals, top_k=CANDIDATE_POOL_SIZE)
        results = rerank(query, candidates, top_k=FINAL_TOP_K)
        span.set_attribute(
            "output_results",
            [{"source": r["source"], "rerank_score": r["rerank_score"]} for r in results],
        )

    return {
        "retrieved_results": results,
        "context_chunks": [r["text"] for r in results],
    }
