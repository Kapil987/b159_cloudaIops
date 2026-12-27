"""
Exercise 1: collection + point CRUD, and a bare (unfiltered) search.

Uses random vectors instead of real embeddings on purpose -- this
exercise is about Qdrant mechanics (create collection, upsert points,
search), not about embedding quality. Real embeddings show up once
you've got the CRUD shape down.

Run:
    docker run -p 6333:6333 qdrant/qdrant:v1.19.0    # in another terminal
    python 01_crud_and_bare_search.py
"""
import random

from qdrant_client import QdrantClient
from qdrant_client.http import models

COLLECTION = "qdrant_basics_ex1"
VECTOR_DIM = 8  # tiny on purpose -- easy to eyeball, not a real embedding size

client = QdrantClient(url="http://localhost:6333")


def fake_vector() -> list[float]:
    return [random.random() for _ in range(VECTOR_DIM)]


def create_collection() -> None:
    # TODO: if client.collection_exists(COLLECTION) is True, delete it
    # first (client.delete_collection) so this script is safe to rerun.
    # Then call client.create_collection with:
    #   collection_name=COLLECTION
    #   vectors_config=models.VectorParams(size=VECTOR_DIM, distance=models.Distance.COSINE)
    raise NotImplementedError


def upsert_documents() -> None:
    # TODO: build a list of models.PointStruct, one per document below,
    # each with a fake_vector() and a payload={"text": <the doc text>}.
    # Then call client.upsert(collection_name=COLLECTION, points=[...]).
    documents = [
        (1, "The office WiFi password rotates every quarter."),
        (2, "Employees get 20 paid vacation days per year."),
        (3, "Client dinners are reimbursable up to $100 per person."),
        (4, "The parking garage requires a badge for entry."),
        (5, "New hires receive a laptop and a $50 setup budget."),
        (6, "Expense reports must be submitted within 14 days."),
    ]
    raise NotImplementedError


def bare_search() -> None:
    # TODO: build one more fake_vector() to act as a "query vector", and
    # call client.query_points(collection_name=COLLECTION, query=<vector>,
    # limit=3, with_payload=True) -- no filter at all. Print each
    # returned point's id, score, and payload["text"].
    #
    # Since every vector here is random, the "similarity" ranking is
    # meaningless -- that's fine, the point of this exercise is proving
    # the upsert -> search round-trip works, not that the ranking is
    # smart.
    raise NotImplementedError


if __name__ == "__main__":
    create_collection()
    upsert_documents()
    bare_search()


# --- Reflection questions ---
# 1. This exercise used random vectors, so "closest neighbor" carries
#    no real meaning. What is the ONE thing this script actually
#    proves works, independent of vector quality?
# 2. `with_payload=True` was required to see `payload["text"]` in the
#    results. What would searching with `with_payload=False` return
#    instead, and why might a real system (see vector_store.py's
#    search_similar) deliberately choose to skip the payload here?
