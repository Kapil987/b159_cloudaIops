"""
Exercise 3: payload indexing -- why init_qdrant.py creates a KEYWORD
index on `acl` and `status` before anyone ever searches.

Without a payload index, a filtered search still WORKS -- Qdrant falls
back to scanning payloads directly. With a payload index, Qdrant can
look up which points match a filter condition directly, without
touching every point's payload. On a 6-point toy collection like this
one, you will NOT see a measurable difference -- the whole point of
this exercise is to build the collection both ways, look at the
collection info Qdrant reports, and reason about what changes at real
scale (thousands-to-millions of points), since the effect is invisible
here by design.

Run:
    docker run -p 6333:6333 qdrant/qdrant:v1.19.0    # if not already running
    python 03_payload_indexing.py
"""
import random

from qdrant_client import QdrantClient
from qdrant_client.http import models

COLLECTION_NO_INDEX = "qdrant_basics_ex3_no_index"
COLLECTION_WITH_INDEX = "qdrant_basics_ex3_with_index"
VECTOR_DIM = 8
N_POINTS = 6

client = QdrantClient(url="http://localhost:6333")


def fake_vector() -> list[float]:
    return [random.random() for _ in range(VECTOR_DIM)]


def _seed(collection_name: str) -> None:
    points = [
        models.PointStruct(
            id=i,
            vector=fake_vector(),
            payload={"acl": ["public"] if i % 2 == 0 else ["role:hr"]},
        )
        for i in range(N_POINTS)
    ]
    client.upsert(collection_name=collection_name, points=points)


def build_without_index() -> None:
    # TODO: recreate COLLECTION_NO_INDEX (delete if exists, then create
    # with the usual VectorParams), then call _seed(COLLECTION_NO_INDEX).
    # Deliberately do NOT call create_payload_index here.
    raise NotImplementedError


def build_with_index() -> None:
    # TODO: recreate COLLECTION_WITH_INDEX the same way, call
    # _seed(COLLECTION_WITH_INDEX), then additionally call
    # client.create_payload_index(collection_name=COLLECTION_WITH_INDEX,
    # field_name="acl", field_schema=models.PayloadSchemaType.KEYWORD) --
    # exactly what init_qdrant.py does for "acl" and "status".
    raise NotImplementedError


def report(collection_name: str) -> None:
    # TODO: call client.get_collection(collection_name) and print its
    # `payload_schema` field (or the whole info object) -- this is
    # where you can SEE whether an index exists on "acl", instead of
    # just trusting that create_payload_index() silently worked.
    raise NotImplementedError


if __name__ == "__main__":
    build_without_index()
    build_with_index()

    print("--- Collection info: no index ---")
    report(COLLECTION_NO_INDEX)

    print("\n--- Collection info: with index ---")
    report(COLLECTION_WITH_INDEX)


# --- Reflection questions ---
# 1. Both collections here answer a filtered search correctly and, at
#    6 points, at basically the same speed. What specifically changes
#    as the collection grows to 1M points that makes the unindexed
#    version get slower while the indexed version doesn't -- what is
#    Qdrant actually doing differently in each case per query?
# 2. init_qdrant.py indexes exactly two fields: "acl" and "status" --
#    the two fields search_similar()'s filter uses. What would be the
#    cost (not just "no benefit") of adding a payload index on a field
#    you never filter on?
# 3. If you forgot to create the payload index before ingesting a
#    million real chunks, would you be stuck, or can you add the index
#    after the fact? What would you expect to happen to already-loaded
#    data if you called create_payload_index() on a collection that
#    already has points in it?
