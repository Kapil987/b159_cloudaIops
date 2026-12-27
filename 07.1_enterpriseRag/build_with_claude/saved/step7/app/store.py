"""One small database file for documents, chunks, the job queue and messages. The full app uses Postgres, Qdrant and Redis."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB = Path("data/app.db")
TABLES = """
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY, name TEXT, version INTEGER, access TEXT, text TEXT,
    uploaded_by TEXT, status TEXT);      -- pending, approved, active, old, rejected, failed
CREATE TABLE IF NOT EXISTS chunks (document_id INTEGER, text TEXT, vector TEXT);
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY, document_id INTEGER, tries INTEGER DEFAULT 0, taken_at REAL DEFAULT 0);
CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, user TEXT, question TEXT, answer TEXT);
"""


@contextmanager
def database():
    """Everything inside one `with` block is saved together, or not at all."""
    DB.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB, timeout=10, isolation_level=None)
    con.row_factory = sqlite3.Row
    con.executescript(TABLES)
    con.execute("BEGIN IMMEDIATE")
    try:
        yield con
        con.execute("COMMIT")
    except BaseException:
        con.execute("ROLLBACK")
        raise
    finally:
        con.close()
