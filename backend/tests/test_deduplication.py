"""
Tests for data deduplication module (B1).

Tests trigram similarity, temporal/venue proximity, and merge functionality.
"""

import pytest
from datetime import datetime, timezone, timedelta
from uuid import UUID

try:
    from backend.dedupe import (
        find_duplicate_candidates,
        merge_events,
        batch_deduplicate,
        get_canonical_event,
        get_event_aliases,
    )
    from backend.db import run_sql
except ImportError:
    from dedupe import (
        find_duplicate_candidates,
        merge_events,
        batch_deduplicate,
        get_canonical_event,
        get_event_aliases,
    )
    from db import run_sql


def setup_test_events():
    """Create test events for deduplication testing."""
    
    # Clear existing test data
    run_sql("delete from app.event_aliases")
    run_sql("delete from app.events where title like 'Test Event%' or title like 'Duplicate%'")
    
    # Create canonical event
    canonical = run_sql(
        """
        insert into app.events 
        (title, description, provider, external_id, start_at, end_at, venue_name, lat, lon)
        values (:title, :desc, :provider, :ext_id, :start, :end, :venue, :lat, :lon)
        returning id
        """,
        {
            "title": "Test Event: Jazz Night at Meyerhoff",
            "desc": "A fun jazz night",
            "provider": "ticketmaster",
            "ext_id": "tm_001",
            "start": datetime(2025, 10, 30, 19, 0, 0, tzinfo=timezone.utc),
            "end": datetime(2025, 10, 30, 22, 0, 0, tzinfo=timezone.utc),
            "venue": "Meyerhoff Symphony Hall",
            "lat": 39.2850,
            "lon": -76.6170,
        }
    ).first()
    
    canonical_id = UUID(canonical[0])
    
    # Create similar duplicate (high trigram similarity)
    dup1 = run_sql(
        """
        insert into app.events 
        (title, description, provider, external_id, start_at, end_at, venue_name, lat, lon)
        values (:title, :desc, :provider, :ext_id, :start, :end, :venue, :lat, :lon)
        returning id
        """,
        {
            "title": "Test Event: Jazz Night at Meyerhoff Hall",  # ~95% similar
            "desc": "A fun jazz night at the hall",
            "provider": "eventbrite",
            "ext_id": "eb_001",
            "start": datetime(2025, 10, 30, 19, 15, 0, tzinfo=timezone.utc),  # 15 min later
            "end": datetime(2025, 10, 30, 22, 15, 0, tzinfo=timezone.utc),
            "venue": "Meyerhoff Symphony Hall",
            "lat": 39.2851,  # ~10m away
            "lon": -76.6171,
        }
    ).first()
    
    dup1_id = UUID(dup1[0])
    
    # Create different event (should not be duplicate)
    other = run_sql(
        """
        insert into app.events 
        (title, description, provider, external_id, start_at, end_at, venue_name, lat, lon)
        values (:title, :desc, :provider, :ext_id, :start, :end, :venue, :lat, :lon)
        returning id
        """,
        {
            "title": "Classical Concert at Strathmore Hall",
            "desc": "A classical music concert",
            "provider": "ticketmaster",
            "ext_id": "tm_002",
            "start": datetime(2025, 10, 31, 19, 0, 0, tzinfo=timezone.utc),  # different day
            "end": datetime(2025, 10, 31, 22, 0, 0, tzinfo=timezone.utc),
            "venue": "Strathmore Hall",
            "lat": 38.9850,  # different location
            "lon": -77.1350,
        }
    ).first()
    
    other_id = UUID(other[0])
    
    return canonical_id, dup1_id, other_id


def test_find_duplicate_candidates():
    """Test finding duplicate candidates using trigram similarity."""
    
    canonical_id, dup1_id, other_id = setup_test_events()
    
    # Query for duplicates of the canonical event
    result = run_sql("select title, start_at, venue_name, lat, lon from app.events where id = :id",
                     {"id": str(canonical_id)}).first()
    title, start_at, venue_name, lat, lon = result
    
    candidates = find_duplicate_candidates(
        canonical_id,
        title,
        venue_name,
        start_at,
        lat,
        lon
    )
    
    # Should find dup1 but not other
    assert len(candidates) > 0
    candidate_ids = [UUID(c["id"]) for c in candidates]
    assert dup1_id in candidate_ids
    assert other_id not in candidate_ids
    
    # Check similarity score
    dup_candidate = next((c for c in candidates if c["id"] == str(dup1_id)), None)
    assert dup_candidate is not None
    assert dup_candidate["title_sim"] > 0.8


def test_merge_events():
    """Test merging duplicate events into canonical."""
    
    canonical_id, dup1_id, other_id = setup_test_events()
    
    # Merge duplicate into canonical
    merge_events(canonical_id, dup1_id)
    
    # Verify duplicate now points to canonical
    result = run_sql(
        "select canonical_event_id from app.events where id = :id",
        {"id": str(dup1_id)}
    ).first()
    assert UUID(result[0]) == canonical_id
    
    # Verify alias was created
    aliases = get_event_aliases(canonical_id)
    assert len(aliases) > 0
    alias_sources = [a["source"] for a in aliases]
    assert "eventbrite" in alias_sources


def test_get_canonical_event():
    """Test retrieving canonical event ID."""
    
    canonical_id, dup1_id, other_id = setup_test_events()
    
    # Merge first
    merge_events(canonical_id, dup1_id)
    
    # Get canonical for duplicate
    result = get_canonical_event(dup1_id)
    assert result == canonical_id
    
    # Get canonical for non-duplicate (should return self)
    result = get_canonical_event(canonical_id)
    assert result == canonical_id


def test_batch_deduplicate():
    """Test batch deduplication across multiple events."""
    
    setup_test_events()
    
    # Run batch deduplication
    stats = batch_deduplicate(limit=10)
    
    assert "duplicates_found" in stats
    assert "merges_successful" in stats
    assert stats["duplicates_found"] > 0
    assert stats["merges_successful"] >= 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
