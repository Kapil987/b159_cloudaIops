"""Cut documents into chunks, and build the search index from the documents that are active now."""
import json

from qdrant_client import QdrantClient, models

from app.store import database


def chunk_text(text: str, size: int = 500) -> list[str]:
    """Join whole paragraphs until a chunk is about `size` characters."""
    chunks, current = [], ""
    for paragraph in text.split("\n\n"):
        if current and len(current) + len(paragraph) > size:
            chunks.append(current)
            current = paragraph
        else:
            current = f"{current}\n\n{paragraph}".strip()
    return chunks + [current]


def active_ids() -> tuple:
    """Changes when a document is added or replaced. The search uses it to know when to rebuild."""
    with database() as db:
        return tuple(r["id"] for r in db.execute("SELECT id FROM documents WHERE status = 'active' ORDER BY id"))


def load_chunks() -> tuple[list[dict], list]:
    with database() as db:
        rows = db.execute(
            "SELECT chunks.text, vector, name, version, access FROM chunks "
            "JOIN documents ON documents.id = document_id WHERE status = 'active'"
        ).fetchall()
    chunks = [{"text": r["text"], "source": f"{r['name']} v{r['version']}", "access": r["access"]} for r in rows]
    return chunks, [json.loads(r["vector"]) for r in rows]


def build_index(chunks: list[dict], vectors: list) -> QdrantClient:
    db = QdrantClient(":memory:")
    db.create_collection("docs", vectors_config=models.VectorParams(size=1024, distance=models.Distance.COSINE))
    if chunks:
        points = [models.PointStruct(id=i, vector=v, payload=c) for i, (v, c) in enumerate(zip(vectors, chunks))]
        db.upsert("docs", points)
    return db
