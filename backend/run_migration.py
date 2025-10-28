"""Helper script to run SQL migrations."""
import sys
from db import engine
from sqlalchemy import text

def run_migration(filename):
    """Run a SQL migration file."""
    with open(filename, 'r') as f:
        sql = f.read()
    
    with engine.begin() as conn:
        conn.execute(text(sql))
    print(f"✓ Migration {filename} applied successfully")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python run_migration.py <migration_file.sql>")
        sys.exit(1)
    
    run_migration(sys.argv[1])

