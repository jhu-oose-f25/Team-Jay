import os
import logging
from typing import Any, Mapping, Optional

from sqlalchemy import create_engine, text
from sqlalchemy.engine import CursorResult, Engine

logger = logging.getLogger(__name__)

# Database URL must be provided via environment variable for security
# NEVER hardcode credentials in source code!
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError(
        "DATABASE_URL environment variable is required. "
        "Please set it in your .env file or environment. "
        "See env.example for template."
    )

# Validate Supabase connection string format if using pooler
if "pooler.supabase.com" in DATABASE_URL:
    if ":6543" in DATABASE_URL:
        # Transaction mode: username should be postgres.[project-ref]
        if not ("postgres." in DATABASE_URL.split("@")[0] if "@" in DATABASE_URL else False):
            logger.warning(
                "Supabase Transaction mode connection string detected, but username format may be incorrect. "
                "Expected format: postgresql://postgres.[project-ref]:[password]@... "
                "Please copy the connection string directly from Supabase Dashboard → Settings → Database → Transaction mode."
            )
    elif ":5432" in DATABASE_URL:
        logger.warning(
            "Using Supabase Session mode (port 5432). This has very limited connection limits. "
            "Consider switching to Transaction mode (port 6543) for better performance. "
            "See SUPABASE_CONNECTION_FIX.md for instructions."
        )

# Shared SQLAlchemy engine reused across the backend.
# Optimized for Supabase connection limits
# IMPORTANT: For Supabase Session mode (port 5432), max connections = pool_size
# For Transaction mode (port 6543), you can use higher limits
# If using pooler.supabase.com, consider switching to Transaction mode (port 6543)

# Detect if using Supabase pooler and adjust settings
is_supabase_pooler = "pooler.supabase.com" in (DATABASE_URL or "")
is_session_mode = ":5432" in (DATABASE_URL or "")

if is_supabase_pooler and is_session_mode:
    # Session mode: very limited connections (pool_size = max connections)
    pool_size = 2
    max_overflow = 2
    logger.warning(
        "Using Supabase Session mode pooler. Consider switching to Transaction mode (port 6543) "
        "for better connection limits. Current limits: pool_size=2, max_overflow=2"
    )
else:
    # Transaction mode or direct connection: can use more connections
    pool_size = 3
    max_overflow = 5

engine: Engine = create_engine(
    DATABASE_URL, 
    connect_args={"sslmode": "require"},
    pool_size=pool_size,
    max_overflow=max_overflow,
    pool_pre_ping=True,  # Validate connections before use
    pool_recycle=300,    # Recycle connections every 5 minutes
    pool_timeout=30,     # Timeout to get connection from pool
    echo_pool=False,      # Set to True for debugging connection pool issues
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


def run_sql_first(query: Any, params: Optional[Mapping[str, Any]] = None) -> Optional[dict]:
    """
    Execute SQL and return the first row as a plain dict while the connection is open.

    This buffers the row before the connection closes, avoiding "cursor already closed".
    """
    params = params or {}
    if isinstance(query, str):
        query = text(query)
    with engine.begin() as conn:
        result = conn.execution_options(stream_results=False).execute(query, params)
        row = result.fetchone()
        return dict(row._mapping) if row else None


def run_sql_all(query: Any, params: Optional[Mapping[str, Any]] = None) -> list[dict]:
    """
    Execute SQL and return all rows as a list of dicts while the connection is open.

    This buffers all rows before the connection closes, avoiding "cursor already closed".
    """
    params = params or {}
    if isinstance(query, str):
        query = text(query)
    with engine.begin() as conn:
        result = conn.execution_options(stream_results=False).execute(query, params)
        rows = result.fetchall()
        return [dict(row._mapping) for row in rows]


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
