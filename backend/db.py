import os
from typing import Any, Mapping, Optional

from sqlalchemy import create_engine, text
from sqlalchemy.engine import CursorResult, Engine

# Prefer environment variable so deployments can override without code changes.
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres.aqaptkkmbmxrecosltfw:team-jay12345%21@aws-1-us-east-2.pooler.supabase.com:5432/postgres?sslmode=require",
)

# Shared SQLAlchemy engine reused across the backend.
# Optimized for Supabase connection limits
engine: Engine = create_engine(
    DATABASE_URL, 
    connect_args={"sslmode": "require"},
    pool_size=2,         # Reduced for Supabase limits
    max_overflow=3,      # Reduced overflow
    pool_pre_ping=True,  # Validate connections before use
    pool_recycle=1800,   # Recycle connections every 30 minutes
    pool_timeout=30,     # Timeout after 30 seconds
)


def run_sql(query: Any, params: Optional[Mapping[str, Any]] = None) -> CursorResult[Any]:
    """
    Execute SQL with automatic transaction handling.

    Accepts either a raw SQL string or a SQLAlchemy clause object.
    Returns a CursorResult with data buffered to avoid connection closure issues.
    """
    params = params or {}
    if isinstance(query, str):
        query = text(query)

    with engine.begin() as conn:
        # Use execution options to buffer results before connection closes
        result = conn.execution_options(stream_results=False).execute(query, params)
        return result


def sync_event_geom() -> int:
    """
    Sync the geom column for all events with lat/lon but missing geom.
    
    This is useful for:
    - Backfilling after the PostGIS migration
    - Fixing any events where geom got out of sync
    
    Returns:
        Number of events updated
    """
    result = run_sql(
        text("""
            SET search_path = app, public;
            UPDATE events
            SET geom = ST_SetSRID(ST_MakePoint(lon, lat), 4326)
            WHERE geom IS NULL 
              AND lat IS NOT NULL 
              AND lon IS NOT NULL
        """)
    )
    return result.rowcount
