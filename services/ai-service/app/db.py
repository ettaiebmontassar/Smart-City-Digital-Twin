"""Pooled database access (psycopg2) with dict-returning cursors."""
from __future__ import annotations

import os
import time
from contextlib import contextmanager

import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2.pool import ThreadedConnectionPool

from .config import settings

_pool: ThreadedConnectionPool | None = None

# Sized for full-scale ingestion (10k+ devices): uvicorn serves sync endpoints
# from a thread pool, so the connection pool must be at least as large to avoid
# "connection pool exhausted" under concurrent batch inserts.
DB_POOL_MIN = int(os.getenv("DB_POOL_MIN", "4"))
DB_POOL_MAX = int(os.getenv("DB_POOL_MAX", "50"))


def init_pool(retries: int = 30) -> None:
    global _pool
    last_err = None
    # statement_timeout is a safety net: no single query may hog a pooled
    # connection indefinitely (a runaway dashboard query once jammed the pool).
    for attempt in range(retries):
        try:
            _pool = ThreadedConnectionPool(
                DB_POOL_MIN, DB_POOL_MAX, dsn=settings.DATABASE_URL,
                options="-c statement_timeout=20000",
            )
            return
        except psycopg2.OperationalError as exc:
            last_err = exc
            print(f"[db] not ready ({attempt+1}/{retries}): {exc}", flush=True)
            time.sleep(2)
    raise RuntimeError(f"DB pool init failed: {last_err}")


@contextmanager
def get_conn():
    if _pool is None:
        init_pool()
    conn = _pool.getconn()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        _pool.putconn(conn)


def query(sql: str, params=None) -> list[dict]:
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params or ())
            return cur.fetchall()


def query_one(sql: str, params=None) -> dict | None:
    rows = query(sql, params)
    return rows[0] if rows else None


def execute(sql: str, params=None) -> dict | None:
    """Execute a write; return the first row if the statement RETURNs one."""
    with get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params or ())
            if cur.description:
                return cur.fetchone()
            return None
