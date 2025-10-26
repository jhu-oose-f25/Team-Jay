"""
Integrity checks for deduplication and provenance data.

Validates:
- No circular aliases
- No orphaned canonical references
- Unique constraint on (source, source_event_id)
"""

from typing import List, Dict, Any

try:
    from .db import run_sql
except ImportError:
    from db import run_sql


def check_no_circular_aliases() -> Dict[str, Any]:
    """
    Check that there are no circular canonical references.
    
    A circular reference would be:
    event A -> canonical B -> canonical A (creates a loop)
    
    Returns:
        Dict with 'passed' bool and 'issues' list
    """
    
    query = """
    select 
      ea1.id as alias1_id,
      ea1.canonical_event_id as event_a,
      ea2.id as alias2_id,
      ea2.canonical_event_id as event_b
    from app.event_aliases ea1
    join app.event_aliases ea2 on 
      ea1.canonical_event_id = ea2.source_event_id
      and ea2.canonical_event_id = ea1.source_event_id
    """
    
    result = run_sql(query)
    issues = [dict(row) for row in result]
    
    return {
        "check_name": "no_circular_aliases",
        "passed": len(issues) == 0,
        "issues": issues,
    }


def check_no_orphaned_canonical_refs() -> Dict[str, Any]:
    """
    Check that canonical_event_id references always point to existing events.
    
    Returns:
        Dict with 'passed' bool and 'issues' list
    """
    
    query = """
    select 
      e.id,
      e.title,
      e.canonical_event_id,
      e.provider,
      e.external_id
    from app.events e
    where 
      e.canonical_event_id is not null
      and e.canonical_event_id not in (select id from app.events)
    """
    
    result = run_sql(query)
    issues = [dict(row) for row in result]
    
    return {
        "check_name": "no_orphaned_canonical_refs",
        "passed": len(issues) == 0,
        "issues": issues,
    }


def check_unique_source_event_ids() -> Dict[str, Any]:
    """
    Check that (source, source_event_id) pairs are unique across aliases.
    
    Returns:
        Dict with 'passed' bool and 'violations' list
    """
    
    query = """
    select 
      source,
      source_event_id,
      count(*) as num_aliases,
      array_agg(canonical_event_id) as canonical_ids
    from app.event_aliases
    group by source, source_event_id
    having count(*) > 1
    """
    
    result = run_sql(query)
    violations = [dict(row) for row in result]
    
    return {
        "check_name": "unique_source_event_ids",
        "passed": len(violations) == 0,
        "violations": violations,
    }


def check_alias_canonical_exists() -> Dict[str, Any]:
    """
    Check that all canonical_event_id references in aliases point to existing events.
    
    Returns:
        Dict with 'passed' bool and 'issues' list
    """
    
    query = """
    select 
      ea.id as alias_id,
      ea.source,
      ea.source_event_id,
      ea.canonical_event_id
    from app.event_aliases ea
    where ea.canonical_event_id not in (select id from app.events)
    """
    
    result = run_sql(query)
    issues = [dict(row) for row in result]
    
    return {
        "check_name": "alias_canonical_exists",
        "passed": len(issues) == 0,
        "issues": issues,
    }


def check_self_canonical() -> Dict[str, Any]:
    """
    Check that no event is its own canonical reference.
    
    Returns:
        Dict with 'passed' bool and 'issues' list
    """
    
    query = """
    select 
      id,
      title,
      canonical_event_id
    from app.events
    where id = canonical_event_id
    """
    
    result = run_sql(query)
    issues = [dict(row) for row in result]
    
    return {
        "check_name": "self_canonical",
        "passed": len(issues) == 0,
        "issues": issues,
    }


def run_all_checks() -> Dict[str, Any]:
    """
    Run all integrity checks and return aggregated results.
    
    Returns:
        Dict with individual check results and overall 'all_passed' status
    """
    
    checks = [
        check_no_circular_aliases(),
        check_no_orphaned_canonical_refs(),
        check_unique_source_event_ids(),
        check_alias_canonical_exists(),
        check_self_canonical(),
    ]
    
    all_passed = all(check.get("passed", False) for check in checks)
    
    return {
        "all_passed": all_passed,
        "checks": checks,
        "timestamp": None,  # Will be set by API layer
    }
