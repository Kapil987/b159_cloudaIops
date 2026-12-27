"""
Shared connection helper for all exercises in this folder — given to you
complete, not a TODO. Mirrors `38_rag_selfhosted_stack/app/db.py`
exactly: one function, one DSN read from the environment.
"""
import os

import psycopg
from dotenv import load_dotenv

load_dotenv()


def get_connection() -> psycopg.Connection:
    return psycopg.connect(os.environ["POSTGRES_DSN"])
