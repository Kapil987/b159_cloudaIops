"""
One-off cleanup for duplicate chunks created by the pre-fix worker
crash-loop (see worker.py's _supersede_previous_versions try/except and
vector_store.py's mark_superseded): a stale Qdrant point during
supersede used to raise, leave the ingestion message unacked, and get
it redelivered forever -- each retry re-chunked the same file and
inserted a fresh set of chunks under new random chunk_ids, so the same
(doc_id, chunk_index, content_hash) can end up with several duplicate
rows, all still status='active' and all equally matched by search.

Safe to rerun -- it's a no-op once no duplicates remain. Only removes
duplicates WITHIN the same doc_id (never touches genuinely different
documents/versions that happen to share content).

Run:
    python dedupe_chunks.py           # dry run -- reports what it would delete
    python dedupe_chunks.py --apply   # actually deletes the duplicates
"""
import sys

from app.db import get_connection
from app.retrieval.vector_store import delete_chunks

apply = "--apply" in sys.argv

with get_connection() as conn:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT doc_id, chunk_index, content_hash, array_agg(chunk_id ORDER BY created_at)
            FROM chunks
            GROUP BY doc_id, chunk_index, content_hash
            HAVING count(*) > 1
            """
        )
        duplicate_groups = cur.fetchall()

if not duplicate_groups:
    print("No duplicate chunks found.")
    sys.exit(0)

to_delete = []
for doc_id, chunk_index, content_hash, chunk_ids in duplicate_groups:
    keep, *rest = chunk_ids  # earliest by created_at
    print(f"doc_id={doc_id} chunk_index={chunk_index}: keeping {keep}, removing {len(rest)} duplicate(s)")
    to_delete.extend(str(c) for c in rest)

print(f"\n{len(duplicate_groups)} duplicate group(s), {len(to_delete)} row(s) to remove.")

if not apply:
    print("\nDry run only -- rerun with --apply to actually delete these.")
    sys.exit(0)

with get_connection() as conn:
    with conn.cursor() as cur:
        cur.execute("DELETE FROM chunks WHERE chunk_id = ANY(%s)", (to_delete,))
    conn.commit()

delete_chunks(to_delete)

print(f"Deleted {len(to_delete)} duplicate chunk(s) from Postgres and Qdrant.")
