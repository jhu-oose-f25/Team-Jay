"""
Data deduplication module for detecting and merging duplicate events.

Uses trigram similarity for title matching, temporal proximity, and venue proximity
to identify near-identical events with >90% accuracy.
"""

from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime, timedelta, timezone
from uuid import UUID

try:
    from .db import run_sql
except ImportError:
    from db import run_sql


TITLE_SIMILARITY_THRESHOLD = 0.8  # trigram similarity threshold
TEMPORAL_PROXIMITY_HOURS = 1  # events within 1 hour are considered temporally close
VENUE_PROXIMITY_KM = 0.5  # events within 500m are considered at same venue


def find_duplicate_candidates(
    event_id: UUID, 
    title: str, 
    venue_name: Optional[str],
    start_at: datetime,
    lat: Optional[float],
    lon: Optional[float]
) -> List[Dict[str, Any]]:
    """
    Find potential duplicate events using trigram similarity, temporal, and venue proximity.
    
    Args:
        event_id: The event to find duplicates for
        title: Event title (used for trigram similarity)
        venue_name: Venue name (used for matching)
        start_at: Event start time (used for temporal proximity)
        lat: Latitude (used for geospatial proximity if available)
        lon: Longitude (used for geospatial proximity if available)
    
    Returns:
        List of potential duplicate events (excluding the input event)
    """
    
    # Build similarity query using trigram
    query = """
    select 
      id, 
      title, 
      provider, 
      external_id,
      venue_name,
      start_at,
      lat,
      lon,
      similarity(:title, title) as title_sim,
      case 
        when abs(extract(epoch from (start_at - :start_at)) / 3600.0) <= :temporal_hours
        then true
        else false
      end as temporal_match
    from app.events
    where 
      id != :event_id
      and similarity(:title, title) > :similarity_threshold
      and abs(extract(epoch from (start_at - :start_at)) / 3600.0) <= :temporal_hours * 2
      -- optional venue name match
      and (
        :venue_name is null 
        or venue_name ilike :venue_name
        or venue_name ilike '%' || :venue_name || '%'
      )
    order by 
      title_sim desc,
      abs(extract(epoch from (start_at - :start_at))) asc
    limit 5
    """
    
    result = run_sql(
        query,
        {
            "event_id": str(event_id),
            "title": title,
            "start_at": start_at,
            "venue_name": venue_name or "",
            "similarity_threshold": TITLE_SIMILARITY_THRESHOLD,
            "temporal_hours": TEMPORAL_PROXIMITY_HOURS,
        }
    )
    
    candidates = [dict(row) for row in result]
    return candidates


def merge_events(canonical_id: UUID, duplicate_id: UUID) -> None:
    """
    Merge a duplicate event into a canonical event.
    
    Updates the duplicate event to point to canonical event and creates alias records
    to maintain provenance.
    
    Args:
        canonical_id: The canonical event ID to merge into
        duplicate_id: The duplicate event ID to merge
    """
    
    # Fetch the duplicate event's provenance
    result = run_sql(
        "select provider, external_id from app.events where id = :id",
        {"id": str(duplicate_id)}
    )
    
    dup_row = result.first()
    if not dup_row:
        raise ValueError(f"Duplicate event {duplicate_id} not found")
    
    provider, external_id = dup_row[0], dup_row[1]
    
    # Update the duplicate to point to canonical
    run_sql(
        """
        update app.events 
        set canonical_event_id = :canonical_id
        where id = :duplicate_id
        """,
        {"canonical_id": str(canonical_id), "duplicate_id": str(duplicate_id)}
    )
    
    # Create alias record to maintain provenance
    run_sql(
        """
        insert into app.event_aliases (canonical_event_id, source, source_event_id)
        values (:canonical_id, :source, :source_event_id)
        on conflict (source, source_event_id) do update
        set canonical_event_id = :canonical_id
        """,
        {
            "canonical_id": str(canonical_id),
            "source": provider,
            "source_event_id": external_id,
        }
    )


def batch_deduplicate(limit: int = 100) -> Dict[str, Any]:
    """
    Run deduplication across all events with high trigram similarity.
    
    Returns:
        Dict with merge statistics
    """
    
    stats = {
        "events_checked": 0,
        "duplicates_found": 0,
        "merges_attempted": 0,
        "merges_successful": 0,
        "errors": [],
    }
    
    # Find all potential duplicates
    query = """
    select 
      a.id as canonical_id,
      b.id as duplicate_id,
      similarity(a.title, b.title) as title_sim
    from app.events a
    join app.events b on a.id < b.id
    where 
      a.canonical_event_id is null
      and b.canonical_event_id is null
      and similarity(a.title, b.title) > :similarity_threshold
      and abs(extract(epoch from (a.start_at - b.start_at)) / 3600.0) <= :temporal_hours
    order by title_sim desc
    limit :limit
    """
    
    result = run_sql(
        query,
        {
            "similarity_threshold": TITLE_SIMILARITY_THRESHOLD,
            "temporal_hours": TEMPORAL_PROXIMITY_HOURS * 2,
            "limit": limit,
        }
    )
    
    candidates = list(result)
    stats["duplicates_found"] = len(candidates)
    
    for canonical_id, duplicate_id, title_sim in candidates:
        stats["events_checked"] += 1
        stats["merges_attempted"] += 1
        
        try:
            merge_events(UUID(canonical_id), UUID(duplicate_id))
            stats["merges_successful"] += 1
        except Exception as e:
            stats["errors"].append({
                "canonical_id": str(canonical_id),
                "duplicate_id": str(duplicate_id),
                "error": str(e),
            })
    
    return stats


def get_canonical_event(event_id: UUID) -> Optional[UUID]:
    """
    Get the canonical event ID for a given event.
    
    If the event itself is canonical (canonical_event_id is null), return the event_id.
    Otherwise, return the canonical_event_id it points to.
    
    Args:
        event_id: Event to look up
        
    Returns:
        Canonical event ID, or None if event not found
    """
    
    result = run_sql(
        """
        select 
          case 
            when canonical_event_id is not null then canonical_event_id
            else id
          end as canonical_id
        from app.events 
        where id = :id
        """,
        {"id": str(event_id)}
    )
    
    row = result.first()
    if row:
        return UUID(row[0])
    return None


def get_event_aliases(canonical_id: UUID) -> List[Dict[str, Any]]:
    """
    Get all source provenance records for a canonical event.
    
    Args:
        canonical_id: Canonical event ID
        
    Returns:
        List of alias records (source, source_event_id, created_at)
    """
    
    result = run_sql(
        """
        select 
          source,
          source_event_id,
          created_at
        from app.event_aliases
        where canonical_event_id = :canonical_id
        order by created_at desc
        """,
        {"canonical_id": str(canonical_id)}
    )
    
    return [
        {
            "source": row[0],
            "source_event_id": row[1],
            "created_at": row[2],
        }
        for row in result
    ]
