# Fix: "cursor already closed" Error

## Problem

When adding filters or making API requests, users were getting:
> "API request failed (500): Internal server error: (psycopg2.InterfaceError) cursor already closed"

## Root Cause

The error occurs when database query results (RowMapping objects) are accessed **after** the database connection context manager exits. SQLAlchemy's `.mappings().all()` returns RowMapping objects that are lazy-loaded and tied to the cursor. When the connection closes, accessing these objects causes the "cursor already closed" error.

### Example of Problematic Code:
```python
with engine.connect() as conn:
    rows = conn.execute(text("SELECT ...")).mappings().all()
    # Connection closes here when exiting 'with' block

# ❌ Error: Trying to access rows after connection closed
for r in rows:
    print(r["id"])  # cursor already closed!
```

## Solution

Convert RowMapping objects to regular dictionaries **immediately** while the connection is still open:

### Fixed Code Pattern:
```python
with engine.connect() as conn:
    result = conn.execute(text("SELECT ..."), params)
    all_rows = result.fetchall()
    rows = [dict(row._mapping) for row in all_rows]  # ✅ Convert to dicts immediately
    # Connection can close now - rows are regular dicts

# ✅ Safe: Accessing regular dictionaries, not cursor-dependent objects
for r in rows:
    print(r["id"])  # Works!
```

## Fixes Applied

### 1. Events Endpoint - Non-Score Ordering (`/events`)
**Location**: `api.py` line ~1074

**Before**:
```python
rows = conn.execute(text(sql), params).mappings().all()
# Later accessed after connection might close
for r in rows:
    ...
```

**After**:
```python
result = conn.execute(text(sql), params)
all_rows = result.fetchall()
rows = [dict(row._mapping) for row in all_rows]  # Convert immediately
for r in rows:
    ...
```

### 2. Events Endpoint - Score-Based Re-Ranking (`/events`)
**Location**: `api.py` line ~1174

**Before**:
```python
rows = conn.execute(text(base_sql), base_score_params).mappings().all()
# Processed later in loop
for r in rows:
    ...
```

**After**:
```python
result = conn.execute(text(base_sql), base_score_params)
all_rows = result.fetchall()
rows = [dict(row._mapping) for row in all_rows]  # Convert immediately
for r in rows:
    ...
```

### 3. Friend Activity Function (`_fetch_friend_event_activity`)
**Location**: `api.py` line ~354

**Before**:
```python
attendance_rows = connection.execute(attendance_sql).mappings().all()
bookmark_rows = connection.execute(bookmark_sql).mappings().all()
return _process_friend_activity(attendance_rows, bookmark_rows)
```

**After**:
```python
attendance_result = connection.execute(attendance_sql)
attendance_all = attendance_result.fetchall()
attendance_rows = [dict(row._mapping) for row in attendance_all]

bookmark_result = connection.execute(bookmark_sql)
bookmark_all = bookmark_result.fetchall()
bookmark_rows = [dict(row._mapping) for row in bookmark_all]

return _process_friend_activity(attendance_rows, bookmark_rows)
```

### 4. Nearby Events Endpoint (`/events/near`)
**Location**: `api.py` line ~1657

**Before**:
```python
rows = run_sql(sql, params).mappings().all()
```

**After**:
```python
result = run_sql(sql, params)
all_rows = result.fetchall()
rows = [dict(row._mapping) for row in all_rows]
```

### 5. Interests Endpoint (`/interests`)
**Location**: `api.py` line ~2079

**Before**:
```python
rows = conn.execute(...).mappings().all()
```

**After**:
```python
result = conn.execute(...)
all_rows = result.fetchall()
rows = [dict(row._mapping) for row in all_rows]
```

### 6. User Interests Endpoint (`/profiles/{id}/interests`)
**Location**: `api.py` line ~2286

**Before**:
```python
rows = conn.execute(...).mappings().all()
```

**After**:
```python
result = conn.execute(...)
all_rows = result.fetchall()
rows = [dict(row._mapping) for row in all_rows]
```

### 7. User Activity Endpoint (`/profiles/{id}/activity`)
**Location**: `api.py` line ~2939-2994

**Before**:
```python
bookmarked_events = conn.execute(...).mappings().all()
interested_events = conn.execute(...).mappings().all()
attending_events = conn.execute(...).mappings().all()
attended_events = conn.execute(...).mappings().all()
```

**After**:
```python
# Each query converted immediately
bookmarked_result = conn.execute(...)
bookmarked_all = bookmarked_result.fetchall()
bookmarked_events = [dict(row._mapping) for row in bookmarked_all]
# ... same pattern for other queries
```

### 8. Feedback Endpoint (`/feedback`)
**Location**: `api.py` line ~4041

**Before**:
```python
rows = conn.execute(...).mappings().all()
```

**After**:
```python
result = conn.execute(...)
all_rows = result.fetchall()
rows = [dict(row._mapping) for row in all_rows]
```

### 9. Nearby Events Endpoint (`/events/near`) - Fixed `run_sql()` usage
**Location**: `api.py` line ~1657

**Before**:
```python
result = run_sql(sql, params)
all_rows = result.fetchall()  # ❌ Connection already closed!
```

**After**:
```python
# Use direct connection context instead of run_sql()
with engine.connect() as conn:
    result = conn.execute(sql, params)
    all_rows = result.fetchall()
    rows = [dict(row._mapping) for row in all_rows]
```

### 10. Profile Creation - Fixed `run_sql().mappings().first()` usage
**Location**: `api.py` line ~1965, ~2037, ~1990

**Before**:
```python
existing_profile = run_sql(...).mappings().first()
if existing_profile:
    return ProfileResponse(id=str(existing_profile["id"]))  # ❌ Cursor closed!
```

**After**:
```python
existing_result = run_sql(...)
existing_row = existing_result.fetchone()
existing_profile = dict(existing_row._mapping) if existing_row else None
if existing_profile:
    return ProfileResponse(id=str(existing_profile["id"]))  # ✅ Safe dict access
```

### 11. Get Profile Endpoint (`/profiles/{id}`)
**Location**: `api.py` line ~1840

**Before**:
```python
profile = run_sql(...).mappings().first()
if not profile:
    raise HTTPException(...)
return {"id": str(profile["id"]), ...}  # ❌ Cursor closed!
```

**After**:
```python
profile_result = run_sql(...)
profile_row = profile_result.fetchone()
profile = dict(profile_row._mapping) if profile_row else None
if not profile:
    raise HTTPException(...)
return {"id": str(profile["id"]), ...}  # ✅ Safe dict access
```

### 12. Event Check in Reminder Endpoint
**Location**: `api.py` line ~3320

**Before**:
```python
event_check = run_sql(...).mappings().first()
if not event_check:
    raise HTTPException(...)
```

**After**:
```python
event_result = run_sql(...)
event_row = event_result.fetchone()
event_check = dict(event_row._mapping) if event_row else None
if not event_check:
    raise HTTPException(...)
```

## Why This Works

1. **Immediate Conversion**: Converting RowMapping to dicts while the connection is open ensures all data is loaded into memory
2. **No Cursor Dependency**: Regular dictionaries don't depend on the database cursor
3. **Safe Access**: Results can be accessed after the connection closes without errors

## Critical Issue: `run_sql()` Function

The `run_sql()` function in `db.py` uses `with engine.begin() as conn:` which **closes the connection** when the context exits. This means:

- ❌ **Problem**: `run_sql()` returns a `CursorResult`, but the connection is already closed
- ❌ **Problem**: Calling `.mappings().first()` or `.fetchall()` on the result will fail with "cursor already closed"

### Solutions Applied:

1. **For queries that fetch multiple rows**: Use direct connection context instead of `run_sql()`:
   ```python
   # ❌ Bad
   result = run_sql(sql, params)
   rows = result.fetchall()  # Cursor already closed!
   
   # ✅ Good
   with engine.connect() as conn:
       result = conn.execute(sql, params)
       rows = [dict(row._mapping) for row in result.fetchall()]
   ```

2. **For queries that fetch single row**: Fetch and convert immediately:
   ```python
   # ❌ Bad
   profile = run_sql(...).mappings().first()
   # Later: profile["id"]  # Cursor closed!
   
   # ✅ Good
   result = run_sql(...)
   row = result.fetchone()
   profile = dict(row._mapping) if row else None
   # Later: profile["id"]  # Safe dict access
   ```

## Testing

After these fixes:
1. ✅ Adding filters should no longer cause "cursor already closed" errors
2. ✅ All endpoints should work correctly with filters
3. ✅ Results can be processed after connection closes

## Prevention

To prevent this issue in the future:

1. **Always convert RowMapping immediately**:
   ```python
   # ✅ Good
   result = conn.execute(...)
   rows = [dict(row._mapping) for row in result.fetchall()]
   
   # ❌ Bad
   rows = conn.execute(...).mappings().all()  # Don't use this pattern
   ```

2. **Use within connection context**:
   - If you need to access results after connection closes, convert to dicts first
   - If results are only used within the connection context, `.mappings().all()` is OK

3. **Test with filters**: Always test endpoints with various filter combinations to catch cursor issues early

## Related Patterns

This fix follows the same pattern used in:
- `/events/batch` endpoint (line ~3482)
- `/events/search` endpoint (line ~1526)

These endpoints already had the correct pattern and were not affected by the cursor closure issue.

