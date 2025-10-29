#!/usr/bin/env python3
"""
Backfill category_id after updating category text column.
This ensures the foreign key relationship is synchronized.
"""
from backend.db import run_sql
from sqlalchemy import text

def main():
    # Step 1: Insert any new categories
    print("Step 1: Inserting new categories...")
    result1 = run_sql(text("""
        set search_path=app,public;
        INSERT INTO categories (slug, name)
        SELECT lower(regexp_replace(trim(category), '\s+', '-')) as slug,
               trim(category) as name
        FROM events
        WHERE category IS NOT NULL AND trim(category) <> ''
        GROUP BY 1,2
        ON CONFLICT (name) DO NOTHING
        RETURNING name;
    """))
    new_cats = [row[0] for row in result1]
    if new_cats:
        print(f"  Added categories: {new_cats}")
    else:
        print("  No new categories needed")

    # Step 2: Backfill category_id for all events
    print("\nStep 2: Backfilling category_id...")
    result2 = run_sql(text("""
        set search_path=app,public;
        UPDATE events e
        SET category_id = c.id
        FROM categories c
        WHERE c.name = trim(e.category)
          AND (e.category_id IS DISTINCT FROM c.id);
    """))
    print(f"  Updated {result2.rowcount} events")

    # Step 3: Verify JHU events
    print("\nStep 3: Verifying JHU events...")
    result3 = run_sql(text("""
        set search_path=app,public;
        SELECT e.title, e.category, c.name as category_name, e.provider
        FROM events e
        LEFT JOIN categories c ON c.id = e.category_id
        WHERE e.provider = 'jhu_events'
        ORDER BY e.created_at DESC
        LIMIT 10;
    """))
    print("\nJHU Events:")
    for row in result3:
        print(f"  {row[0][:45]:47} | {row[1]:10} | {row[2]:10} | {row[3]}")

if __name__ == "__main__":
    main()

