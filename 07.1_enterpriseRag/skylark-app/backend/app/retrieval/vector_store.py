"""
ROLE: the only module that talks to Qdrant. Chunk vectors live here,
keyed by the same chunk_id UUID used as the primary key in Postgres'
`chunks` table — every result from here lines up 1:1 with a Postgres row.

Postgres still owns everything else (text, source, acl, versioning,
keyword search) — this module is intentionally narrow: upsert, mark a
chunk's vector as superseded, and similarity search. Points at a
self-hosted Qdrant container (settings.QDRANT_URL); no API key needed
for a local instance.
"""
from qdrant_client import QdrantClient
from qdrant_client.http import models

from app.config import settings

client = QdrantClient(url=settings.QDRANT_URL, api_key=settings.QDRANT_API_KEY or None)


def upsert_chunks(chunk_ids: list[str], vectors: list[list[float]], acl: list[str]) -> None:
    points = [
        models.PointStruct(id=chunk_id, vector=vector, payload={"acl": acl, "status": "active"})
        for chunk_id, vector in zip(chunk_ids, vectors)
    ]
    client.upsert(collection_name=settings.QDRANT_COLLECTION, points=points)


def mark_superseded(chunk_ids: list[str]) -> None:
    """Flips status->superseded on each chunk's Qdrant payload, so
    search_similar() (which filters status=active) stops returning it —
    mirrors the same status update ingest.py/worker.py already make on
    the Postgres chunks row for the same chunk_ids.

    Filters to IDs that actually exist first: Qdrant's set_payload fails
    its ENTIRE batch if even one point id is missing (e.g. a stale
    Postgres chunk row left over from a point that got wiped
    out-of-band) -- without this, one bad id would silently block every
    other still-valid point in the same call from ever being marked
    superseded, leaving them searchable indefinitely."""
    if not chunk_ids:
        return

    existing = client.retrieve(
        collection_name=settings.QDRANT_COLLECTION, ids=chunk_ids, with_payload=False, with_vectors=False
    )
    existing_ids = [point.id for point in existing]
    missing = set(chunk_ids) - {str(i) for i in existing_ids}
    if missing:
        print(f"Warning: {len(missing)} chunk id(s) not found in Qdrant, skipping: {sorted(missing)}")
    if not existing_ids:
        return

    client.set_payload(
        collection_name=settings.QDRANT_COLLECTION,
        payload={"status": "superseded"},
        points=existing_ids,
    )


def delete_chunks(chunk_ids: list[str]) -> None:
    """Removes points outright (not the same as mark_superseded, which
    just flips a payload flag) -- used by dedupe_chunks.py to actually
    remove duplicate points a crash-loop retry created, not merely hide
    them from search."""
    if not chunk_ids:
        return
    client.delete(
        collection_name=settings.QDRANT_COLLECTION,
        points_selector=models.PointIdsList(points=chunk_ids),
    )


def search_similar(
    query_vector: list[float], principals: list[str] | None = None, top_k: int = 3
) -> list[tuple[str, float]]:
    """Returns [(chunk_id, score), ...] ordered by similarity. principals:
    see app.retrieval.search for the ACL-filtering convention this
    mirrors — pass None to skip ACL filtering entirely."""
    must = [models.FieldCondition(key="status", match=models.MatchValue(value="active"))]
    if principals is not None:
        must.append(models.FieldCondition(key="acl", match=models.MatchAny(any=principals)))

    response = client.query_points(
        collection_name=settings.QDRANT_COLLECTION,
        query=query_vector,
        query_filter=models.Filter(must=must),
        limit=top_k,
        with_payload=False,
    )
    return [(str(point.id), point.score) for point in response.points]
