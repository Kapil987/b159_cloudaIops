"""Read the documents, cut them into chunks and put them in Qdrant."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from qdrant_client import QdrantClient, models

from app.models import embed

DOCS = Path("sample_docs")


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


def load_chunks() -> list[dict]:
    chunks = []
    for path in sorted(DOCS.rglob("*.txt")):
        if "old_version" in path.parts:
            continue
        for text in chunk_text(path.read_text(encoding="utf-8")):
            chunks.append({"text": text, "source": path.name, "access": path.parent.name})
    return chunks


def build_index(chunks: list[dict]) -> QdrantClient:
    db = QdrantClient(":memory:")
    db.create_collection("docs", vectors_config=models.VectorParams(size=1024, distance=models.Distance.COSINE))
    with ThreadPoolExecutor(4) as pool:
        vectors = list(pool.map(embed, [c["text"] for c in chunks]))
    db.upsert("docs", [models.PointStruct(id=i, vector=v, payload=c) for i, (v, c) in enumerate(zip(vectors, chunks))])
    return db
