#!/usr/bin/env python3
"""Run a database migration file."""
import sys
from pathlib import Path
from backend.db import run_sql
from sqlalchemy import text

def main():
    if len(sys.argv) < 2:
        print("Usage: python -m backend.run_migration <migration_file.sql>")
        sys.exit(1)
    
    migration_file = Path(sys.argv[1])
    if not migration_file.exists():
        print(f"Error: Migration file not found: {migration_file}")
        sys.exit(1)
    
    sql = migration_file.read_text()
    print(f"Running migration: {migration_file.name}")
    print("=" * 70)
    
    try:
        run_sql(text(sql))
        print(f"\n✅ Migration completed successfully: {migration_file.name}")
    except Exception as e:
        print(f"\n❌ Migration failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
