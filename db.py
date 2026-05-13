"""Database connection helper."""

import os
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_SERIALIZABLE
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    """Return a new PostgreSQL connection in SERIALIZABLE isolation.

    SERIALIZABLE is the strictest isolation level and gives us full ACID
    isolation across concurrent transactions.
    """
    conn = psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "pace_sql"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "postgres"),
    )
    conn.set_isolation_level(ISOLATION_LEVEL_SERIALIZABLE)
    # psycopg2 starts a transaction automatically on the first statement,
    # so we only need to call commit() / rollback() ourselves.
    return conn


def run_script(conn, path):
    """Execute a .sql file (used for loading schema.sql)."""
    with open(path, "r") as f:
        sql = f.read()
    with conn.cursor() as cur:
        cur.execute(sql)
    conn.commit()
