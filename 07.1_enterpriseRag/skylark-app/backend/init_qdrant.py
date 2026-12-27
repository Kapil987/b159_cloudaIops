"""
Creates the Qdrant collection if it doesn't already exist, against the
self-hosted Qdrant container (QDRANT_URL, no API key needed for a local
instance). Safe to rerun (mirrors init_db.py's idempotent style).

Run:
    python init_qdrant.py
    python init_qdrant.py --wipe   # drop and recreate the collection
"""
import sys

from qdrant_client.http import models

from app.config import settings
from app.retrieval.embedding import EMBEDDING_DIM
from app.retrieval.vector_store import client

wipe = "--wipe" in sys.argv

if wipe and client.collection_exists(settings.QDRANT_COLLECTION):
    client.delete_collection(settings.QDRANT_COLLECTION)
    print(f"Deleted collection '{settings.QDRANT_COLLECTION}'.")

if not client.collection_exists(settings.QDRANT_COLLECTION):
    client.create_collection(
        collection_name=settings.QDRANT_COLLECTION,
        vectors_config=models.VectorParams(size=EMBEDDING_DIM, distance=models.Distance.COSINE),
    )
    # Keyword indexes on the payload fields search_similar() filters by —
    # without these, Qdrant still works but falls back to a full scan per
    # filtered search instead of an index lookup.
    client.create_payload_index(
        collection_name=settings.QDRANT_COLLECTION, field_name="acl", field_schema=models.PayloadSchemaType.KEYWORD
    )
    client.create_payload_index(
        collection_name=settings.QDRANT_COLLECTION, field_name="status", field_schema=models.PayloadSchemaType.KEYWORD
    )
    print(f"Created collection '{settings.QDRANT_COLLECTION}' ({EMBEDDING_DIM}-dim, Cosine).")
else:
    print(f"Collection '{settings.QDRANT_COLLECTION}' already exists — nothing to do.")
