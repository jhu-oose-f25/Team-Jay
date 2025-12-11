#!/usr/bin/env python3
"""
Process staging events into the main events table.

This script moves events from staging_events to the main events table,
handling deduplication and data transformation.
"""

import sys
import os
from datetime import datetime
from typing import Dict, Any, Optional
import logging

# Add the backend directory to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.db import run_sql
from sqlalchemy import text

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def get_category_id(category_name: str) -> Optional[int]:
    """Get or create category ID for a category name."""
    # For now, we'll skip categories and just use the category text field
    # This can be enhanced later when the categories system is fully set up
    return None


def process_staging_event(staging_event: Dict[str, Any]) -> bool:
    """Process a single staging event into the main events table."""
    try:
        # Map staging fields to main events table
        category_id = get_category_id(staging_event.get('category'))
        
        # Handle provider mapping (staging uses 'source', events uses 'provider')
        provider = staging_event.get('source', 'unknown')
        
        # Calculate end_at if not provided
        end_at = staging_event.get('end_at')
        if not end_at and staging_event.get('start_at'):
            # Default to 2 hours after start
            from datetime import timedelta
            end_at = staging_event['start_at'] + timedelta(hours=2)
        
        # Insert into main events table
        # Note: geom is computed from lat/lon using PostGIS
        insert_query = text("""
            SET search_path = app, public;
            INSERT INTO events (
                provider, external_id, title, description, start_at, end_at, url,
                price, category, venue_name, address_line1, city, state,
                lat, lon, geom, organizer_name, created_at, updated_at
            ) VALUES (
                :provider, :external_id, :title, :description, :start_at, :end_at, :url,
                :price, :category, :venue_name, :address_line1, :city, :state,
                :lat, :lon, 
                CASE 
                    WHEN :lat IS NOT NULL AND :lon IS NOT NULL 
                    THEN ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)
                    ELSE NULL
                END,
                :organizer_name, NOW(), NOW()
            )
            ON CONFLICT (provider, external_id) DO UPDATE SET
                title = EXCLUDED.title,
                description = EXCLUDED.description,
                start_at = EXCLUDED.start_at,
                end_at = EXCLUDED.end_at,
                url = EXCLUDED.url,
                price = EXCLUDED.price,
                category = EXCLUDED.category,
                venue_name = EXCLUDED.venue_name,
                address_line1 = EXCLUDED.address_line1,
                city = EXCLUDED.city,
                state = EXCLUDED.state,
                lat = EXCLUDED.lat,
                lon = EXCLUDED.lon,
                geom = CASE 
                    WHEN EXCLUDED.lat IS NOT NULL AND EXCLUDED.lon IS NOT NULL 
                    THEN ST_SetSRID(ST_MakePoint(EXCLUDED.lon, EXCLUDED.lat), 4326)
                    ELSE NULL
                END,
                organizer_name = EXCLUDED.organizer_name,
                updated_at = NOW()
        """)
        
        params = {
            'provider': provider,
            'external_id': staging_event.get('external_id', ''),
            'title': staging_event.get('title', ''),
            'description': staging_event.get('description', ''),
            'start_at': staging_event.get('start_at'),
            'end_at': end_at,
            'url': staging_event.get('url'),
            'price': staging_event.get('price_min'),  # Use min price for simplicity
            'category': staging_event.get('category'),
            'venue_name': staging_event.get('venue_name'),
            'address_line1': staging_event.get('venue_address'),
            'city': staging_event.get('city'),
            'state': staging_event.get('state'),
            'lat': staging_event.get('latitude'),
            'lon': staging_event.get('longitude'),
            'organizer_name': staging_event.get('organizer_name'),
        }
        
        run_sql(insert_query, params)
        
        # Mark staging event as processed
        run_sql(
            text("UPDATE staging_events SET processing_status = 'processed', processed_at = NOW() WHERE id = :id"),
            {"id": staging_event['id']}
        )
        
        return True
        
    except Exception as e:
        logger.error(f"Error processing staging event {staging_event.get('id')}: {e}")
        
        # Mark staging event as failed
        try:
            run_sql(
                text("UPDATE staging_events SET processing_status = 'failed', processed_at = NOW() WHERE id = :id"),
                {"id": staging_event['id']}
            )
        except Exception:
            pass
        
        return False


def process_all_staging_events():
    """Process all pending staging events."""
    logger.info("Starting to process staging events...")
    
    # Get all pending staging events
    staging_events = run_sql(
        text("""
            SELECT id, source, external_id, title, description, start_at, end_at, url,
                   venue_name, venue_address, city, state, latitude, longitude,
                   category, price_min, price_max, organizer_name, created_at
            FROM staging_events 
            WHERE processing_status = 'pending'
            ORDER BY created_at ASC
        """)
    ).mappings().all()
    
    logger.info(f"Found {len(staging_events)} pending staging events")
    
    processed = 0
    failed = 0
    
    for staging_event in staging_events:
        if process_staging_event(dict(staging_event)):
            processed += 1
            logger.info(f"Processed: {staging_event['title']}")
        else:
            failed += 1
    
    logger.info(f"Processing complete: {processed} processed, {failed} failed")
    return processed, failed


if __name__ == "__main__":
    try:
        processed, failed = process_all_staging_events()
        print(f"✅ Processing complete: {processed} events processed, {failed} failed")
        sys.exit(0 if failed == 0 else 1)
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        print(f"❌ Processing failed: {e}")
        sys.exit(1)
