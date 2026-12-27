"""Find the chunks that can answer the question."""
from functools import lru_cache

from langsmith import traceable

from app.ingest import build_index, load_chunks
from app.models import embed


@lru_cache
def index():
    chunks = load_chunks()
    return chunks, build_index(chunks)


@traceable(run_type="retriever")
def search(question: str, top_k: int = 3) -> list[dict]:
    _, db = index()
    return [hit.payload for hit in db.query_points("docs", query=embed(question), limit=top_k).points]
