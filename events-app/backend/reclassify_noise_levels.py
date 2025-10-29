#!/usr/bin/env python3
"""
Re-classify existing events with noise levels using LLM/heuristic classification.

Usage:
    python -m backend.reclassify_noise_levels [--dry-run] [--limit 100]
"""

import argparse
from typing import Dict, Any
from sqlalchemy import text
from backend.db import run_sql
from backend.classify import classify_event_noise_level
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def get_events_to_classify(limit: int = None) -> list[Dict[str, Any]]:
    """Fetch events that need noise level classification."""
    sql = """
        set search_path=app,public;
        SELECT id, title, description, category, noise_level
        FROM events
        WHERE noise_level IS NULL OR noise_level = 'medium'
        ORDER BY created_at DESC
    """
    
    params = {}
    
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
            'category': row[3],
            'current_noise_level': row[4]
        })
    
    return events


def update_event_noise_level(event_id: str, noise_level: str, confidence: float, model: str, dry_run: bool = False):
    """Update the noise level of an event."""
    if dry_run:
        logger.info(f"[DRY RUN] Would update event {event_id} to noise_level '{noise_level}' (confidence={confidence:.2f}, model={model})")
        return
    
    sql = text("""
        set search_path=app,public;
        UPDATE events
        SET noise_level = :noise_level,
            noise_level_confidence = :confidence,
            noise_level_model = :model,
            updated_at = now()
        WHERE id = :event_id
    """)
    
    run_sql(sql, {
        "event_id": event_id,
        "noise_level": noise_level,
        "confidence": confidence,
        "model": model
    })
    
    logger.info(f"✅ Updated event {event_id} to noise_level '{noise_level}' (confidence={confidence:.2f}, model={model})")


def main():
    parser = argparse.ArgumentParser(description="Re-classify existing events with noise levels using LLM")
    parser.add_argument("--dry-run", action="store_true", help="Don't actually update the database")
    parser.add_argument("--limit", type=int, help="Maximum number of events to process")
    
    args = parser.parse_args()
    
    logger.info("🔍 Fetching events to classify for noise levels...")
    events = get_events_to_classify(limit=args.limit)
    
    logger.info(f"Found {len(events)} events to process")
    
    if args.dry_run:
        logger.info("🔧 DRY RUN MODE - No changes will be made to the database")
    
    quiet_count = 0
    medium_count = 0
    loud_count = 0
    
    for i, event in enumerate(events, 1):
        logger.info(f"\n[{i}/{len(events)}] Processing: {event['title'][:60]}")
        logger.info(f"  Current: {event['current_noise_level'] or 'NULL'}, Category: {event['category']}")
        
        # Classify the event
        noise_level, confidence, model = classify_event_noise_level({
            'title': event['title'],
            'description': event['description'],
            'category': event['category']
        })
        
        update_event_noise_level(event['id'], noise_level, confidence, model, dry_run=args.dry_run)
        
        if noise_level == 'quiet':
            quiet_count += 1
        elif noise_level == 'medium':
            medium_count += 1
        elif noise_level == 'loud':
            loud_count += 1
    
    logger.info(f"\n{'='*70}")
    logger.info(f"📊 Summary:")
    logger.info(f"  Total processed: {len(events)}")
    logger.info(f"  🔇 Quiet events: {quiet_count}")
    logger.info(f"  🔉 Medium events: {medium_count}")
    logger.info(f"  🔊 Loud events: {loud_count}")
    
    if args.dry_run:
        logger.info(f"\n💡 This was a DRY RUN. Run without --dry-run to apply changes.")


if __name__ == "__main__":
    main()

