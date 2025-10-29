# backend/scripts/backfill_group_type.py
from sqlalchemy import text
from backend.db import run_sql
from backend.classify import classify_event_group_type, persist_group_type
import time

BATCH = 25   # was 200
time.sleep(0.2)  # tiny pause between rows to avoid burstiness

def main():
    while True:
        rows = run_sql(text("""
            set search_path=app,public;
            SELECT e.id, e.title, e.description, e.venue_name, e.provider, c.name AS category
            FROM events e
            LEFT JOIN categories c ON c.id = e.category_id
            WHERE e.group_type IS NULL
            ORDER BY e.created_at NULLS LAST, e.start_at ASC
            LIMIT :n
        """), {"n": BATCH}).mappings().all()

        if not rows:
            print("Done.")
            break

        for r in rows:
            label, conf, model, ph = classify_event_group_type(r)
            persist_group_type(r["id"], label, conf, model, ph)
        print(f"Processed {len(rows)}")

if __name__ == "__main__":
    main()
