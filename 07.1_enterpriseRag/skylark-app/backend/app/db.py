import psycopg
from app.config import settings


def get_connection() -> psycopg.Connection:
    return psycopg.connect(settings.POSTGRES_DSN)
