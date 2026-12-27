"""
ROLE: shared embedding client. embed_query() is used by search.py (dense
retrieval); embed_texts() is used at ingestion time (ingest.py/worker.py)
and by semantic chunking.

Calls Bedrock Titan Text Embeddings V2 through the self-hosted Bifrost
gateway (settings.BIFROST_URL), using the OpenAI-compatible /v1/embeddings
endpoint via the `openai` SDK — Bifrost's own config maps
settings.EMBEDDING_MODEL to the actual Bedrock model ID on the backend.
Every call is rate-limited (app/retrieval/rate_limiter.py) since Bedrock
enforces its own throughput limits.

EMBEDDING_DIM matches Titan Text Embeddings V2's default output
dimension (1024) — NOT 768 like the all-mpnet-base-v2 model used in
sibling projects. init_qdrant.py's collection is sized from this
constant, so changing EMBEDDING_MODEL to a different-dimension model
requires recreating the collection (init_qdrant.py --wipe).
"""
from openai import OpenAI

from app.config import settings
from app.retrieval.rate_limiter import acquire

EMBEDDING_DIM = 1024
BATCH_SIZE = 1  # the gateway returns only one embedding per call, so send one text at a time

_client = OpenAI(api_key=settings.BIFROST_API_KEY or "not-needed", base_url=settings.BIFROST_URL)


def embed_query(text: str) -> list[float]:
    acquire(cost=1)
    response = _client.embeddings.create(model=settings.EMBEDDING_MODEL, input=[text])
    return response.data[0].embedding


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    vectors = []
    for start in range(0, len(texts), BATCH_SIZE):
        batch = texts[start : start + BATCH_SIZE]
        acquire(cost=len(batch))
        response = _client.embeddings.create(model=settings.EMBEDDING_MODEL, input=batch)
        vectors.extend(item.embedding for item in response.data)
    return vectors
