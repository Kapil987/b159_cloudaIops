"""
Exercise 4: the shared-ID join -- how 38_rag_selfhosted_stack connects
Qdrant and Postgres with NO foreign key at all.

In the real project: upsert_chunks() stores each chunk's vector in
Qdrant keyed by chunk_id (a UUID). The exact same chunk_id is the
primary key of a row in Postgres' `chunks` table (text, source, acl,
s3_key, ...). search_similar() returns [(chunk_id, score), ...] from
Qdrant; search.py then does a single Postgres query
"WHERE chunk_id = ANY(%s::uuid[])" to hydrate those IDs into full rows.
Two databases, one shared key, zero foreign keys.

Here, a plain Python dict stands in for Postgres -- the mechanics are
identical, just without a real database.

Run:
    docker run -p 6333:6333 qdrant/qdrant:v1.19.0    # if not already running
    python 04_shared_id_join.py
"""
import random
import uuid

from qdrant_client import QdrantClient
from qdrant_client.http import models

COLLECTION = "qdrant_basics_ex4"
VECTOR_DIM = 8

client = QdrantClient(url="http://localhost:6333")

# Stand-in for Postgres' `chunks` table: chunk_id -> full row.
# In the real project this data lives in Postgres, NOT in Qdrant's
# payload -- Qdrant only ever stores the vector + acl/status here.
FAKE_POSTGRES: dict[str, dict] = {}


def fake_vector() -> list[float]:
    return [random.random() for _ in range(VECTOR_DIM)]


def seed() -> list[str]:
    """Creates 5 fake chunks, each with the SAME chunk_id used as both
    the Qdrant point id and the FAKE_POSTGRES dict key. Returns the
    list of chunk_ids created."""
    texts = [
        "Full-time employees receive 20 paid vacation days annually.",
        "Guest WiFi password rotates every quarter.",
        "Client entertainment expenses reimbursable up to $100/person.",
        "Visitor parking is on level 1 of the garage.",
        "Expense reports must be submitted within 14 days.",
    ]

    chunk_ids = [str(uuid.uuid4()) for _ in texts]

    # TODO: recreate COLLECTION, then for each (chunk_id, text):
    #   - upsert a Qdrant PointStruct with id=chunk_id, vector=fake_vector(),
    #     payload={"acl": ["public"], "status": "active"} (Qdrant does NOT
    #     get the text -- that's Postgres' job in the real project)
    #   - store FAKE_POSTGRES[chunk_id] = {"chunk_id": chunk_id, "text": text,
    #     "source": "handbook.txt"}
    raise NotImplementedError

    return chunk_ids


def search_and_hydrate(query_vector: list[float], top_k: int = 3) -> list[dict]:
    """
    Mirrors app/retrieval/search.py's search():
      1. Query Qdrant for the top_k nearest chunk_ids + scores (no
         payload needed from Qdrant -- just id + score).
      2. Hydrate those chunk_ids by looking them up in FAKE_POSTGRES
         (in the real project: a single "WHERE chunk_id = ANY(...)"
         SQL query).
      3. Return full dicts (text/source/similarity), sorted by score
         descending -- the join happens entirely in application code,
         keyed by chunk_id.
    """
    # TODO: implement steps 1-3 described above.
    raise NotImplementedError


if __name__ == "__main__":
    chunk_ids = seed()
    print(f"Seeded {len(chunk_ids)} chunks, e.g. {chunk_ids[0]}")

    results = search_and_hydrate(fake_vector())
    for r in results:
        print(r)


# --- Reflection questions ---
# 1. Qdrant's payload here never stores the chunk's text, only
#    acl/status. Postgres never stores a vector. What's the cost of
#    keeping these in sync as two separate writes (one to each
#    database) instead of putting everything in one system -- what
#    could go wrong if the Qdrant upsert succeeds but the Postgres
#    insert fails (or vice versa)?
# 2. This pattern has no foreign key constraint enforcing that every
#    Qdrant point id has a matching Postgres row. What real-world event
#    (think about mark_superseded() and ingestion re-runs) could leave
#    a chunk_id in one database but not the other, and who is
#    responsible for catching that drift?
# 3. Why look up chunk_ids in Postgres AFTER the Qdrant search, instead
#    of storing the full chunk text directly in Qdrant's payload and
#    skipping Postgres for reads entirely? What would that trade away?
