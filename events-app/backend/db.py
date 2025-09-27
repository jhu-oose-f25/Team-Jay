# backend/db.py
import os
from pathlib import Path
from sqlalchemy import create_engine, text
from sqlalchemy.sql.elements import TextClause  # <-- add this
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
    pool_size=5,
    max_overflow=5,
    pool_recycle=1800,
    connect_args={"sslmode": "require"},
)

def run_sql(sql, params: dict | None = None):
    # accept str or TextClause
    stmt = sql if isinstance(sql, TextClause) else text(sql)
    with ENGINE.begin() as conn:
        return conn.execute(stmt, params or {})
