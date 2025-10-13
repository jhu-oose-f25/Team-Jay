import os
from typing import Any, Mapping

from sqlalchemy import create_engine, text
from sqlalchemy.engine import CursorResult, Engine

# Prefer environment variable so deployments can override without code changes.
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres.aqaptkkmbmxrecosltfw:team-jay12345%21@aws-1-us-east-2.pooler.supabase.com:5432/postgres?sslmode=require",
)

# Shared SQLAlchemy engine reused across the backend.
engine: Engine = create_engine(DATABASE_URL, connect_args={"sslmode": "require"})


def run_sql(query: Any, params: Mapping[str, Any] | None = None) -> CursorResult[Any]:
    """
    Execute SQL with automatic transaction handling.

    Accepts either a raw SQL string or a SQLAlchemy clause object.
    Returns the resulting CursorResult so callers can fetch rows as needed.
    """
    params = params or {}
    if isinstance(query, str):
        query = text(query)

    with engine.begin() as conn:
        return conn.execute(query, params)
