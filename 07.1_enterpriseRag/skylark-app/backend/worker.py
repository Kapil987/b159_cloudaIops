"""
Ingestion worker, now consuming Redis Streams instead of SQS.

Polls the ingestion queue for { doc_id, s3_key } messages, downloads the file
from S3, and runs the same parse -> chunk -> embed -> insert pipeline as
ingest.py, using the ACL already stored on the `documents` row (set at
upload time by pages/1_Upload_Document.py or api.py's /upload).

Run:
    python worker.py
    python worker.py --once   # process a single message and exit (for testing)
"""
import hashlib
import sys
import tempfile
import uuid
from pathlib import Path

from app.db import get_connection
from app.ingestion.chunking import chunk_text
from app.ingestion.loaders import parse_file
from app.observability import tracer
from app.retrieval.embedding import embed_texts
from app.retrieval.vector_store import mark_superseded, upsert_chunks
from app.storage.s3 import download_file
from app.storage.queue import poll_messages, delete_message


def _get_document(doc_id: str) -> dict | None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT filename, s3_key, acl, sensitivity_level, doc_family_id, version_number
                FROM documents WHERE doc_id = %s
                """,
                (doc_id,),
            )
            row = cur.fetchone()

    if row is None:
        return None
    return {
        "filename": row[0],
        "s3_key": row[1],
        "acl": row[2],
        "sensitivity_level": row[3],
        "doc_family_id": row[4],
        "version_number": row[5],
    }


def _supersede_previous_versions(doc_family_id, current_doc_id: str) -> None:
    """Once a new version finishes ingesting, mark every other active
    version in the same family as superseded — both the documents row and
    its chunks — so retrieval (WHERE status='active') stops returning it.
    Also flips the same chunks' status in Qdrant so vector search stops
    ranking their stale embeddings too."""
    if doc_family_id is None:
        return

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT doc_id FROM documents
                WHERE doc_family_id = %s AND doc_id != %s AND status = 'active'
                """,
                (doc_family_id, current_doc_id),
            )
            previous_doc_ids = [row[0] for row in cur.fetchall()]

            all_prev_chunk_ids = []
            for prev_doc_id in previous_doc_ids:
                cur.execute(
                    "UPDATE documents SET status = 'superseded', superseded_at = now() WHERE doc_id = %s",
                    (prev_doc_id,),
                )
                cur.execute(
                    "UPDATE chunks SET status = 'superseded' WHERE doc_id = %s RETURNING chunk_id",
                    (prev_doc_id,),
                )
                all_prev_chunk_ids.extend(str(row[0]) for row in cur.fetchall())
        conn.commit()

    mark_superseded(all_prev_chunk_ids)

    if previous_doc_ids:
        print(f"Superseded previous versions: {[str(d) for d in previous_doc_ids]}")


def process_message(doc_id: str, s3_key: str) -> None:
    with tracer.span("worker_process_message", doc_id=doc_id, s3_key=s3_key) as span:
        doc = _get_document(doc_id)
        if doc is None:
            # Rare read-replica/propagation lag — not the upload race, since
            # the documents row is created before the message is enqueued.
            # Let the stream redeliver; the message stays in the consumer
            # group's PEL until acked (see app/storage/queue.py).
            raise RuntimeError(f"documents row not found for doc_id={doc_id}")

        span.set_attribute("filename", doc["filename"])
        span.set_attribute("version", doc["version_number"])

        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("UPDATE documents SET status = 'processing' WHERE doc_id = %s", (doc_id,))
            conn.commit()

        file_bytes = download_file(s3_key)

        suffix = Path(doc["filename"]).suffix
        with tempfile.NamedTemporaryFile(suffix=suffix) as tmp:
            tmp.write(file_bytes)
            tmp.flush()
            text = parse_file(tmp.name)

        chunks = chunk_text(text)

        embeddings = embed_texts(chunks)
        # The same document always gets the same ids, so a retry never creates duplicates.
        chunk_ids = [str(uuid.uuid5(uuid.UUID(doc_id), str(i))) for i in range(len(chunks))]
        upsert_chunks(chunk_ids, embeddings, doc["acl"])

        with get_connection() as conn:
            with conn.cursor() as cur:
                for i, (chunk, chunk_id) in enumerate(zip(chunks, chunk_ids)):
                    content_hash = hashlib.sha256(chunk.encode("utf-8")).hexdigest()
                    cur.execute(
                        """
                        INSERT INTO chunks
                            (chunk_id, doc_id, chunk_index, content_hash,
                             text, source, acl, sensitivity_level, status)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (chunk_id) DO NOTHING
                        """,
                        (
                            chunk_id,
                            doc_id,
                            i,
                            content_hash,
                            chunk,
                            doc["filename"],
                            doc["acl"],
                            doc["sensitivity_level"],
                            "active",
                        ),
                    )
                cur.execute("UPDATE documents SET status = 'active' WHERE doc_id = %s", (doc_id,))
            conn.commit()

        # The new version is live now. If hiding the old one fails, log it and carry on.
        try:
            _supersede_previous_versions(doc["doc_family_id"], doc_id)
        except Exception as e:
            print(f"Warning: failed to supersede previous versions of doc_family_id={doc['doc_family_id']}: {e}")

        print(
            f"Processed doc_id={doc_id} ({doc['filename']}, v{doc['version_number']}) "
            f"— {len(chunks)} chunks."
        )


def run(once: bool = False) -> None:
    print("Worker started — polling Redis Streams...")
    while True:
        messages = poll_messages(max_messages=1, wait_seconds=10)
        if not messages:
            if once:
                print("No messages available.")
                return
            continue

        for msg in messages:
            body = msg["body"]
            try:
                process_message(body["doc_id"], body["s3_key"])
                delete_message(msg["receipt_handle"])
            except Exception as e:
                print(f"Failed to process {body}: {e}")
                # Don't ack — the message stays in the consumer group's PEL
                # for later reclaim/redelivery instead of being lost.

        if once:
            return


if __name__ == "__main__":
    run(once="--once" in sys.argv)
