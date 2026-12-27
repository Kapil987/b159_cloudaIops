"""
Create the tables if they don't already exist. Safe to run against a
fresh DB or an existing one. Metadata only — run init_qdrant.py
separately to set up the vector collection.

Run:
    python init_db.py
"""
from pathlib import Path
from app.db import get_connection

schema_sql = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")

with get_connection() as conn:
    with conn.cursor() as cur:
        cur.execute(schema_sql)
    conn.commit()

print("Schema applied: tables users, documents, chunks, feedback are present.")
