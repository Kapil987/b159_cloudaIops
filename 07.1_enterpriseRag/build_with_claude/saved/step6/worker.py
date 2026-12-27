"""
Takes one job at a time from the queue, cuts the document, embeds it and makes it searchable.

    uv run worker.py            keep running
    uv run worker.py --once     finish the waiting jobs, then stop
    uv run worker.py --crash    stop in the middle of a job, to test the queue
"""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from app.ingest import chunk_text
from app.models import embed
from app.store import database

RETRY_AFTER = 10  # seconds. A job that takes longer than this is seen as crashed
MAX_TRIES = 3


def take_job():
    """A taken job stays in the queue until it is finished, so a crash can't lose it."""
    with database() as db:
        job = db.execute(
            "SELECT jobs.*, name, version, text FROM jobs JOIN documents ON documents.id = document_id "
            "WHERE taken_at < ? ORDER BY jobs.id", (time.time() - RETRY_AFTER,)
        ).fetchone()
        if job and job["tries"] >= MAX_TRIES:
            db.execute("DELETE FROM jobs WHERE id = ?", (job["id"],))
            db.execute("UPDATE documents SET status = 'failed' WHERE id = ?", (job["document_id"],))
            print(f"{job['name']}: gave up after {MAX_TRIES} tries")
            return None
        if job:
            db.execute("UPDATE jobs SET tries = tries + 1, taken_at = ? WHERE id = ?", (time.time(), job["id"]))
        return job


def work(job) -> None:
    print(f"{job['name']} v{job['version']}: working, try {job['tries'] + 1}")
    chunks = chunk_text(job["text"])
    if "--crash" in sys.argv:
        raise SystemExit("CRASH in the middle of the job!")
    with ThreadPoolExecutor(4) as pool:
        vectors = list(pool.map(embed, chunks))

    # One transaction: the new version appears and the old one disappears at the same moment.
    with database() as db:
        if not db.execute("DELETE FROM jobs WHERE id = ?", (job["id"],)).rowcount:
            return  # another worker already finished it
        db.executemany(
            "INSERT INTO chunks VALUES (?, ?, ?)", [(job["document_id"], c, json.dumps(v)) for c, v in zip(chunks, vectors)]
        )
        newer = db.execute(
            "SELECT 1 FROM documents WHERE name = ? AND version > ? AND status = 'active'", (job["name"], job["version"])
        ).fetchone()
        if not newer:
            db.execute("UPDATE documents SET status = 'old' WHERE name = ? AND status = 'active'", (job["name"],))
        db.execute("UPDATE documents SET status = ? WHERE id = ?", ("old" if newer else "active", job["document_id"]))
    print(f"{job['name']} v{job['version']}: ready")


def jobs_left() -> int:
    with database() as db:
        return db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]


if __name__ == "__main__":
    print("Worker started. Ctrl+C to stop.")
    try:
        while "--once" not in sys.argv or jobs_left():
            job = take_job()
            if job is None:
                time.sleep(1)
                continue
            try:
                work(job)
            except Exception as error:
                print(f"{job['name']}: failed, it will be tried again. {error}")
    except KeyboardInterrupt:
        print("Worker stopped.")
