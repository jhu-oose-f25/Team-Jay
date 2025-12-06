import os
from typing import Any, Mapping, Optional

from sqlalchemy import create_engine, text
from sqlalchemy.engine import CursorResult, Engine

# Database URL must be provided via environment variable for security
# NEVER hardcode credentials in source code!
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError(
        "DATABASE_URL environment variable is required. "
        "Please set it in your .env file or environment. "
        "See env.example for template."
    )

# Shared SQLAlchemy engine reused across the backend.
# Optimized for Supabase connection limits
engine: Engine = create_engine(
    DATABASE_URL, 
    connect_args={"sslmode": "require"},
    pool_size=5,         # Increased pool size for better concurrency
    max_overflow=10,     # Allow more overflow connections
    pool_pre_ping=True,  # Validate connections before use
    pool_recycle=300,    # Recycle connections every 5 minutes
    pool_timeout=30,     # Increased timeout to 30 seconds
)


def run_sql(query: Any, params: Optional[Mapping[str, Any]] = None) -> CursorResult[Any]:
    """
    Execute SQL with automatic transaction handling.

    Accepts either a raw SQL string or a SQLAlchemy clause object.
    Returns a CursorResult with data buffered to avoid connection closure issues.
    
    IMPORTANT: For SELECT queries, you must fetch all data while the connection is open.
    Use .fetchall() or iterate over the result immediately after calling run_sql,
    or use the result within the same scope to avoid "cursor already closed" errors.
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
