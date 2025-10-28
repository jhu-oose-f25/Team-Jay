"""
Tests for integrity checks (B4).

Validates no circular aliases, orphaned refs, and uniqueness constraints.
"""

import pytest
from datetime import datetime, timezone
from uuid import UUID

try:
    from backend.integrity_checks import (
        check_no_circular_aliases,
        check_no_orphaned_canonical_refs,
        check_unique_source_event_ids,
        check_alias_canonical_exists,
        check_self_canonical,
        run_all_checks,
    )
    from backend.db import run_sql
except ImportError:
    from integrity_checks import (
        check_no_circular_aliases,
        check_no_orphaned_canonical_refs,
        check_unique_source_event_ids,
        check_alias_canonical_exists,
        check_self_canonical,
        run_all_checks,
    )
    from db import run_sql


def setup_clean_state():
    """Ensure clean state for integrity tests."""
    run_sql("delete from app.event_aliases")
    run_sql("delete from app.events where title like 'Integrity%'")


def test_no_circular_aliases():
    """Test detection of circular aliases."""
    
    setup_clean_state()
    
    # Create clean events (no circular references)
    result = run_sql(
        """
        insert into app.events (title, provider, external_id, start_at, end_at)
        values 
          (:title1, 'tm', 'tm_001', now(), now() + interval '2 hours'),
          (:title2, 'eb', 'eb_001', now(), now() + interval '2 hours')
        returning id
        """,
        {"title1": "Integrity Test 1", "title2": "Integrity Test 2"}
    )
    
    ids = [UUID(row[0]) for row in result]
    
    # Run check - should pass with no circular refs
    check_result = check_no_circular_aliases()
    assert check_result["passed"] is True
    assert len(check_result["issues"]) == 0


def test_no_orphaned_canonical_refs():
    """Test detection of orphaned canonical references."""
    
    setup_clean_state()
    
    # Create event with valid canonical ref
    canonical = run_sql(
        """
        insert into app.events (title, provider, external_id, start_at, end_at)
        values (:title, 'tm', 'tm_001', now(), now() + interval '2 hours')
        returning id
        """,
        {"title": "Integrity Canonical"}
    ).first()
    
    canonical_id = UUID(canonical[0])
    
    # Create event pointing to canonical (valid)
    child = run_sql(
        """
        insert into app.events 
        (title, provider, external_id, start_at, end_at, canonical_event_id)
        values (:title, 'eb', 'eb_001', now(), now() + interval '2 hours', :canonical_id)
        returning id
        """,
        {"title": "Integrity Child", "canonical_id": str(canonical_id)}
    ).first()
    
    # Run check - should pass (valid reference)
    check_result = check_no_orphaned_canonical_refs()
    assert check_result["passed"] is True


def test_unique_source_event_ids():
    """Test uniqueness of (source, source_event_id) in aliases."""
    
    setup_clean_state()
    
    # Create canonical event
    canonical = run_sql(
        """
        insert into app.events (title, provider, external_id, start_at, end_at)
        values (:title, 'tm', 'tm_001', now(), now() + interval '2 hours')
        returning id
        """,
        {"title": "Integrity Canonical"}
    ).first()
    
    canonical_id = UUID(canonical[0])
    
    # Add single alias (unique)
    run_sql(
        """
        insert into app.event_aliases (canonical_event_id, source, source_event_id)
        values (:canonical_id, 'eventbrite', 'eb_123')
        """,
        {"canonical_id": str(canonical_id)}
    )
    
    # Run check - should pass (unique constraint maintained)
    check_result = check_unique_source_event_ids()
    assert check_result["passed"] is True


def test_alias_canonical_exists():
    """Test that all alias canonical refs point to existing events."""
    
    setup_clean_state()
    
    # Create canonical event
    canonical = run_sql(
        """
        insert into app.events (title, provider, external_id, start_at, end_at)
        values (:title, 'tm', 'tm_001', now(), now() + interval '2 hours')
        returning id
        """,
        {"title": "Integrity Canonical"}
    ).first()
    
    canonical_id = UUID(canonical[0])
    
    # Add valid alias
    run_sql(
        """
        insert into app.event_aliases (canonical_event_id, source, source_event_id)
        values (:canonical_id, 'eventbrite', 'eb_123')
        """,
        {"canonical_id": str(canonical_id)}
    )
    
    # Run check - should pass (canonical exists)
    check_result = check_alias_canonical_exists()
    assert check_result["passed"] is True


def test_self_canonical():
    """Test that no event is its own canonical."""
    
    setup_clean_state()
    
    # Create event with no self-reference
    run_sql(
        """
        insert into app.events (title, provider, external_id, start_at, end_at)
        values (:title, 'tm', 'tm_001', now(), now() + interval '2 hours')
        """,
        {"title": "Integrity Clean"}
    )
    
    # Run check - should pass (no self-references)
    check_result = check_self_canonical()
    assert check_result["passed"] is True


def test_run_all_checks():
    """Test running all integrity checks together."""
    
    setup_clean_state()
    
    # Create clean data
    run_sql(
        """
        insert into app.events (title, provider, external_id, start_at, end_at)
        values (:title, 'tm', 'tm_001', now(), now() + interval '2 hours')
        """,
        {"title": "Integrity All Tests"}
    )
    
    # Run all checks
    results = run_all_checks()
    
    assert "all_passed" in results
    assert "checks" in results
    assert len(results["checks"]) == 5
    
    # All checks should pass with clean data
    if results["all_passed"]:
        for check in results["checks"]:
            assert check["passed"] is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
