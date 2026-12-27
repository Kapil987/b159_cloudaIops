"""Find the chunks that can answer the question: by meaning and by exact words."""
import re
from functools import lru_cache

from langsmith import traceable
from rank_bm25 import BM25Okapi

from app.ingest import build_index, load_chunks
from app.models import embed


@lru_cache
def index():
    chunks = load_chunks()
    return chunks, build_index(chunks)


def by_meaning(question: str, top_k: int = 3) -> list[dict]:
    _, db = index()
    return [hit.payload for hit in db.query_points("docs", query=embed(question), limit=top_k).points]


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9-]+", text.lower())  # keeps "dx-407" as one word


def by_words(question: str, top_k: int = 3) -> list[dict]:
    chunks, _ = index()
    scores = BM25Okapi([words(c["text"]) for c in chunks]).get_scores(words(question))
    best = sorted(range(len(chunks)), key=lambda i: scores[i], reverse=True)[:top_k]
    return [chunks[i] for i in best if scores[i] > 0]


def merge(*lists: list[dict], top_k: int = 3) -> list[dict]:
    """Reciprocal Rank Fusion: use the position in each list, because the scores can't be compared."""
    points, found = {}, {}
    for results in lists:
        for position, chunk in enumerate(results, start=1):
            points[chunk["text"]] = points.get(chunk["text"], 0) + 1 / (60 + position)
            found[chunk["text"]] = chunk
    return [found[text] for text in sorted(points, key=points.get, reverse=True)[:top_k]]


@traceable(run_type="retriever")
def search(question: str, meaning_only: bool = False) -> list[dict]:
    if meaning_only:
        return by_meaning(question)
    return merge(by_words(question), by_meaning(question))
