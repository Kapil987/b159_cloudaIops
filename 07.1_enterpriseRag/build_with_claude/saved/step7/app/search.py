"""Find the chunks that can answer the question, but only the ones this role may read."""
import re
from functools import lru_cache

from langsmith import traceable
from qdrant_client import models
from rank_bm25 import BM25Okapi

from app.access import CAN_READ
from app.ingest import active_ids, build_index, load_chunks
from app.models import embed


@lru_cache(maxsize=1)
def index_for(ids: tuple):
    chunks, vectors = load_chunks()
    return chunks, build_index(chunks, vectors)


def index():
    return index_for(active_ids())  # built again only when a document changes


def by_meaning(question: str, allowed: list[str], top_k: int = 3) -> list[dict]:
    _, db = index()
    only_allowed = models.Filter(must=[models.FieldCondition(key="access", match=models.MatchAny(any=allowed))])
    hits = db.query_points("docs", query=embed(question), query_filter=only_allowed, limit=top_k).points
    return [hit.payload for hit in hits]


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9-]+", text.lower())  # keeps "dx-407" as one word


def by_words(question: str, allowed: list[str], top_k: int = 3) -> list[dict]:
    chunks = [c for c in index()[0] if c["access"] in allowed]
    if not chunks:
        return []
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
def search(question: str, role: str) -> list[dict]:
    allowed = CAN_READ[role]
    return merge(by_words(question, allowed), by_meaning(question, allowed))
