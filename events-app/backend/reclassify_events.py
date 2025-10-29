#!/usr/bin/env python3
"""
Re-classify existing events using LLM-based category classification.

This script will update the categories of existing events (especially JHU events
that were all classified as 'Academic') using the new LLM classification system.

Usage:
    python -m backend.reclassify_events [--dry-run] [--provider jhu_events] [--limit 100]
"""

import argparse
from typing import Dict, Any
from sqlalchemy import text
from backend.db import run_sql
from backend.classify import classify_event_category
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def get_events_to_reclassify(provider: str = None, limit: int = None) -> list[Dict[str, Any]]:
    """Fetch events that need reclassification."""
    sql = """
        set search_path=app,public;
        SELECT id, title, description, category, provider
        FROM events
        WHERE 1=1
    """
    
    params = {}
    
    if provider:
        sql += " AND provider = :provider"
        params["provider"] = provider
    
    # Focus on events that might be miscategorized
    sql += " AND category IN ('Academic', 'Other')"
    
    sql += " ORDER BY created_at DESC"
    
    if limit:
        sql += f" LIMIT :limit"
        params["limit"] = limit
    
    result = run_sql(text(sql), params)
    events = []
    for row in result:
        events.append({
            'id': row[0],
            'title': row[1],
            'description': row[2] or '',
            'current_category': row[3],
            'provider': row[4]
        })
    
    return events


def update_event_category(event_id: str, new_category: str, confidence: float, model: str, dry_run: bool = False):
    """Update the category of an event."""
    if dry_run:
        logger.info(f"[DRY RUN] Would update event {event_id} to category '{new_category}' (confidence={confidence:.2f}, model={model})")
        return
    
    sql = text("""
        set search_path=app,public;
        UPDATE events
        SET category = :category,
            updated_at = now()
        WHERE id = :event_id
    """)
    
    run_sql(sql, {
        "event_id": event_id,
        "category": new_category
    })
    
    logger.info(f"✅ Updated event {event_id} to category '{new_category}' (confidence={confidence:.2f}, model={model})")


def main():
    parser = argparse.ArgumentParser(description="Re-classify existing events using LLM")
    parser.add_argument("--dry-run", action="store_true", help="Don't actually update the database")
    parser.add_argument("--provider", type=str, help="Only reclassify events from this provider (e.g., jhu_events)")
    parser.add_argument("--limit", type=int, help="Maximum number of events to process")
    
    args = parser.parse_args()
    
    logger.info("🔍 Fetching events to reclassify...")
    events = get_events_to_reclassify(provider=args.provider, limit=args.limit)
    
    logger.info(f"Found {len(events)} events to process")
    
    if args.dry_run:
        logger.info("🔧 DRY RUN MODE - No changes will be made to the database")
    
    updated = 0
    skipped = 0
    
    for i, event in enumerate(events, 1):
        logger.info(f"\n[{i}/{len(events)}] Processing: {event['title'][:60]}")
        logger.info(f"  Current category: {event['current_category']}")
        
        # Classify the event
        new_category, confidence, model = classify_event_category({
            'title': event['title'],
            'description': event['description']
        })
        
        if new_category == event['current_category']:
            logger.info(f"  ⏭️  Category unchanged: {new_category}")
            skipped += 1
        else:
            logger.info(f"  🔄 Changing category: {event['current_category']} → {new_category}")
            update_event_category(event['id'], new_category, confidence, model, dry_run=args.dry_run)
            updated += 1
    
    logger.info(f"\n{'='*70}")
    logger.info(f"📊 Summary:")
    logger.info(f"  Total processed: {len(events)}")
    logger.info(f"  Updated: {updated}")
    logger.info(f"  Skipped (no change): {skipped}")
    
    if args.dry_run:
        logger.info(f"\n💡 This was a DRY RUN. Run without --dry-run to apply changes.")


if __name__ == "__main__":
    main()

