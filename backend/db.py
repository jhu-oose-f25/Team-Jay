# backend/db.py
import os
from pathlib import Path
from sqlalchemy import create_engine, text
from sqlalchemy.sql.elements import TextClause
from dotenv import load_dotenv

repo_root = Path(__file__).resolve().parents[1]
backend_dir = Path(__file__).resolve().parent
load_dotenv(repo_root / ".env")
load_dotenv(backend_dir / ".env")

DATABASE_URL = os.environ["DATABASE_URL"].strip()

ENGINE = create_engine(
    DATABASE_URL,
    future=True,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    pool_recycle=3600,
    pool_timeout=30,
    connect_args={"sslmode": "require"},
)

def run_sql(sql, params: dict | None = None):
    # accept str or TextClause
    stmt = sql if isinstance(sql, TextClause) else text(sql)
    try:
        with ENGINE.connect() as conn:
            result = conn.execute(stmt, params or {})
            # Return the result object directly
            return result
    except Exception as e:
        print(f"Database error: {e}")
        raise
