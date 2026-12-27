"""
Exercise 2: ACL-filtered search -- the core pattern from
app/retrieval/vector_store.py's search_similar().

Same 6 documents as exercise 1, but now each one carries an `acl`
payload field (a list of principals allowed to see it -- e.g.
["public"] or ["role:hr"]). A search for a given user should ONLY ever
return documents whose acl overlaps that user's principals -- enforced
INSIDE the Qdrant filter, not by discarding results in Python after
the fact.

Run:
    docker run -p 6333:6333 qdrant/qdrant:v1.19.0    # if not already running
    python 02_acl_filtering.py
"""
import random

from qdrant_client import QdrantClient
from qdrant_client.http import models

COLLECTION = "qdrant_basics_ex2"
VECTOR_DIM = 8

client = QdrantClient(url="http://localhost:6333")


def fake_vector() -> list[float]:
    return [random.random() for _ in range(VECTOR_DIM)]


# (id, text, acl) -- mirrors vector_store.upsert_chunks's
# payload={"acl": acl, "status": "active"} shape, minus "status" for now.
DOCUMENTS = [
    (1, "The office WiFi password rotates every quarter.", ["public"]),
    (2, "Employees get 20 paid vacation days per year.", ["public"]),
    (3, "Executive bonus structure for VP-level roles.", ["role:hr", "role:exec"]),
    (4, "Q3 layoff planning notes -- confidential.", ["role:hr"]),
    (5, "New hires receive a laptop and a $50 setup budget.", ["public"]),
    (6, "Engineering team salary bands by level.", ["role:hr", "role:eng-manager"]),
]


def setup_collection() -> None:
    # TODO: recreate COLLECTION (delete if exists, then create), same
    # as exercise 1.
    raise NotImplementedError


def upsert_documents() -> None:
    # TODO: upsert one PointStruct per DOCUMENTS row, with
    # payload={"text": text, "acl": acl}.
    raise NotImplementedError


def search_as(principals: list[str], top_k: int = 6) -> list[dict]:
    """
    Search with an ACL filter -- only return points whose acl overlaps
    `principals`. Mirrors vector_store.search_similar()'s use of
    FieldCondition + MatchAny.
    """
    # TODO: build models.Filter(must=[
    #     models.FieldCondition(key="acl", match=models.MatchAny(any=principals))
    # ])
    # then call client.query_points(..., query_filter=<that filter>,
    # limit=top_k, with_payload=True) and return a list of
    # {"text": ..., "acl": ...} dicts built from the results.
    raise NotImplementedError


if __name__ == "__main__":
    setup_collection()
    upsert_documents()

    print("--- Search as a regular employee (principals=['public']) ---")
    for r in search_as(["public"]):
        print(r)

    print("\n--- Search as HR (principals=['public', 'role:hr']) ---")
    for r in search_as(["public", "role:hr"]):
        print(r)

    print("\n--- Search as an eng manager (principals=['public', 'role:eng-manager']) ---")
    for r in search_as(["public", "role:eng-manager"]):
        print(r)


# --- Reflection questions ---
# 1. Why filter INSIDE the vector search call (via payload filter)
#    instead of running an unfiltered search and discarding disallowed
#    results in Python afterward? What breaks at scale with the second
#    approach -- think about what top_k means in each case.
# 2. MatchAny(any=principals) returns a point if ANY of its acl values
#    overlaps ANY of the caller's principals. Why is that the right
#    match semantics for ACLs, instead of requiring an EXACT match
#    between the point's acl list and the caller's principals list?
# 3. What happens in this exercise's search_as() if you pass an EMPTY
#    principals list? Try it. Does that feel like the safe default, or
#    a bug waiting to happen -- and how does vector_store.search_similar
#    (principals=None means "skip ACL filtering entirely") avoid that
#    ambiguity?
