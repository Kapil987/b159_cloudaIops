"""
Exercise 3 (OPTIONAL / STRETCH -- needs real AWS Bedrock access with
rerank model access enabled in your account/region).

The real thing exercises 1-2 were mocking: app/retrieval/reranker.py's
_bedrock_rerank(), calling boto3's bedrock-agent-runtime.rerank()
DIRECTLY -- not through Bifrost. Bedrock's rerank API takes a query
plus a list of documents and returns a relevance-sorted list of
indices + scores; it isn't shaped like a chat completion or an
embeddings call, so it doesn't fit Bifrost's OpenAI-compatible proxy
interface the way generation/embedding calls do. That's the whole
reason this is a direct boto3 call in the real project, same pattern
already used for Bedrock Guardrails in app/guardrails/bedrock.py.

Skip this exercise entirely if you don't have AWS credentials with
Bedrock rerank model access -- exercises 1-2 already cover the toggle
and fallback logic this wraps around.

Run (needs `aws configure` set up, and rerank model access granted for
your account/region -- check the AWS Bedrock console under "Model
access"):
    python 03_bedrock_rerank_stretch.py
"""
import boto3

AWS_REGION = "us-east-1"
# amazon.rerank-v1 is the same model reranker.py's BEDROCK_RERANK_MODEL_ARN
# setting points at by default -- check the Bedrock console for the
# exact ARN format available in your account/region.
RERANK_MODEL_ARN = "arn:aws:bedrock:us-east-1::foundation-model/amazon.rerank-v1:0"

QUERY = "How many vacation days do employees get per year?"
DOCUMENTS = [
    "Full-time staff receive twenty paid days off annually, prorated for part-timers.",
    "Employees asking about employee vacation days should check the employee portal.",
    "The office kitchen is restocked every Monday.",
]


def bedrock_rerank(query: str, documents: list[str], top_k: int = 3) -> list[dict]:
    """
    Mirrors reranker.py's _bedrock_rerank() almost exactly, minus the
    chunk-dict bookkeeping (this takes plain strings for simplicity).
    """
    client = boto3.client("bedrock-agent-runtime", region_name=AWS_REGION)

    # TODO: build `sources` -- a list of dicts, one per document, each
    # shaped like:
    #   {"type": "INLINE", "inlineDocumentSource": {"type": "TEXT",
    #    "textDocument": {"text": <doc text>}}}
    sources = None

    # TODO: call client.rerank(
    #     queries=[{"type": "TEXT", "textQuery": {"text": query}}],
    #     sources=sources,
    #     rerankingConfiguration={
    #         "type": "BEDROCK_RERANKING_MODEL",
    #         "bedrockRerankingConfiguration": {
    #             "modelConfiguration": {"modelArn": RERANK_MODEL_ARN},
    #             "numberOfResults": top_k,
    #         },
    #     },
    # )
    response = None

    # TODO: walk response["results"] (each item has "index" and
    # "relevanceScore") and return a list of
    # {"text": documents[item["index"]], "relevance_score": item["relevanceScore"]}
    # in the order Bedrock returned them (already sorted best-first).
    raise NotImplementedError


if __name__ == "__main__":
    for r in bedrock_rerank(QUERY, DOCUMENTS, top_k=3):
        print(f"{r['relevance_score']:.4f}  {r['text']}")


# --- Reflection questions ---
# 1. Compare this to your mock_rerank_score from exercise 1. Both
#    produce a relevance score per document -- what does a real
#    reranking model do differently that a keyword-overlap heuristic
#    structurally can't?
# 2. This call goes directly via boto3, bypassing Bifrost -- the
#    gateway every other LLM call in 38_rag_selfhosted_stack goes
#    through. What observability/consistency do you lose by bypassing
#    the gateway for this one call type, and is that an acceptable
#    trade-off here?
# 3. Bedrock rerank charges per document reranked, per query. If
#    hybrid_search() returns 50 candidates before reranking, what
#    determines whether reranking is worth that cost on every single
#    query vs. only reranking when the initial candidate pool is large
#    or ambiguous?
