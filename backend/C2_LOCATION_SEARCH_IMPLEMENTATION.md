# C2 - Location-Based Search (Radius) Implementation

## Overview
Implemented PostGIS-based geospatial search to find events within a radius of a lat/lon point.

## Files Modified/Created

### 1. Migration: `migrations/009_add_postgis.sql`
- Enables PostGIS extension
- Adds `geom` column (geometry type with SRID 4326)
- Creates GiST index for efficient spatial queries
- Backfills existing events with geom from lat/lon

### 2. API Endpoint: `/events/near`
**Location:** `backend/api.py` (lines 719-829)

**Query Parameters:**
- `lat` (required): Latitude (-90 to 90)
- `lon` (required): Longitude (-180 to 180)  
- `radius` (optional): Search radius in meters (default: 5000m, max: 50000m)
- `limit` (optional): Max results (1-200, default: 50)
- `offset` (optional): Pagination offset (default: 0)

**Response Model:** `NearbyEventsResponse`
```python
{
  "items": [...],      # List of NearbyEventOut objects
  "count": 10,         # Number of results returned
  "query_lat": 39.33,  # Echo of search latitude
  "query_lon": -76.62, # Echo of search longitude
  "radius_m": 5000,    # Echo of search radius
  "latency_ms": 12.5   # Query performance metric
}
```

**Event Model:** `NearbyEventOut`
- All standard event fields
- `distance_m`: Distance from query point in meters (sorted ascending)

**Implementation Details:**
- Uses `ST_DWithin()` for efficient radius filtering
- Uses `ST_Distance()` for calculating exact distances
- Only returns future events (`start_at > now`)
- Results sorted by distance (closest first), then by start_at
- Includes performance tracking (latency_ms)

### 3. Data Sync Helper: `backend/db.py`
**Function:** `sync_event_geom()`
- Syncs geom column for all events with lat/lon but missing geom
- Useful for backfilling after migration
- Returns count of updated events

### 4. Admin Endpoint: `/admin/sync-geom`
**Location:** `backend/api.py` (lines 1504-1526)
- POST endpoint to trigger geom sync
- Returns count of updated events
- Useful for maintenance and backfilling

### 5. Ingest Process: `backend/process_staging.py`
**Updated:** Event insert/update query (lines 51-89)
- Automatically computes `geom` from lat/lon during insert
- Updates `geom` on conflict/update
- Ensures new events always have geom populated

## Database Schema

```sql
-- New column
ALTER TABLE events ADD COLUMN geom geometry(Point, 4326);

-- Spatial index (REQUIRED for performance)
CREATE INDEX idx_events_geom ON events USING GIST (geom);
```

## Running the Migration

```bash
cd events-app/backend
python run_migration.py migrations/009_add_postgis.sql
```

After migration, backfill existing events:
```bash
# Option 1: Via API
curl -X POST http://localhost:8000/admin/sync-geom

# Option 2: Via Python
from backend.db import sync_event_geom
updated = sync_event_geom()
print(f"Updated {updated} events")

# Option 3: Direct SQL
psql -c "UPDATE events SET geom = ST_SetSRID(ST_MakePoint(lon, lat), 4326) WHERE geom IS NULL AND lat IS NOT NULL AND lon IS NOT NULL;"
```

## Testing

### Test 1: Basic Radius Query
```bash
# Johns Hopkins University location
curl "http://localhost:8000/events/near?lat=39.3299013&lon=-76.6230926&radius=5000"
```

Expected:
- Returns events within 5km of JHU
- Results sorted by distance (closest first)
- Each event has `distance_m` field
- Future events only

### Test 2: Small Radius (Downtown Baltimore)
```bash
curl "http://localhost:8000/events/near?lat=39.2904&lon=-76.6122&radius=1000"
```

Expected:
- Returns events within 1km of downtown
- Fewer results than larger radius

### Test 3: Invalid Coordinates (Error Handling)
```bash
# Missing lat
curl "http://localhost:8000/events/near?lon=-76.6122&radius=1000"

# Out of range
curl "http://localhost:8000/events/near?lat=100&lon=-76.6122&radius=1000"
```

Expected:
- HTTP 422 validation error
- Clear error message

### Test 4: Pagination
```bash
curl "http://localhost:8000/events/near?lat=39.33&lon=-76.62&radius=10000&limit=10&offset=0"
curl "http://localhost:8000/events/near?lat=39.33&lon=-76.62&radius=10000&limit=10&offset=10"
```

Expected:
- First 10 results, then next 10
- Consistent ordering between pages

### Test 5: Verify Geom Sync
```bash
curl -X POST http://localhost:8000/admin/sync-geom
```

Expected:
```json
{
  "success": true,
  "updated_count": 123,
  "message": "Successfully synced geom for 123 events"
}
```

## Performance Considerations

1. **Spatial Index**: The GiST index on `geom` is CRITICAL for performance
   - Without it, queries will do full table scans
   - With it, queries scale to millions of events

2. **Query Optimization**:
   - `ST_DWithin()` uses the spatial index efficiently
   - Only computes exact distance for events within radius
   - Orders by pre-computed distance column

3. **Coordinate System**:
   - SRID 4326 = WGS84 (standard lat/lon)
   - Distance in meters (not degrees)
   - Works globally

## Known Limitations

1. **Distance Calculation**: Uses planar distance approximation (good for small areas)
   - For highly accurate long-distance calculations, consider `ST_Distance_Sphere()`
   - Current implementation is fast and accurate enough for Baltimore region

2. **Events Without Coordinates**: Events with NULL lat/lon are excluded
   - These events won't appear in location-based searches
   - Consider geocoding venue addresses if lat/lon is missing

3. **Future Events Only**: Endpoint filters for `start_at > now()`
   - To include past events, modify the WHERE clause

## DoD Checklist

- [x] PostGIS extension enabled
- [x] `geom` column added with proper type (Point, SRID 4326)
- [x] Spatial index created (GiST)
- [x] Migration backfills existing events
- [x] `/events/near` endpoint implemented
- [x] Query parameters validated (lat, lon, radius, limit, offset)
- [x] Returns events within radius sorted by distance
- [x] Distance in meters included in response
- [x] Error handling for invalid coordinates
- [x] Future events only filter
- [x] Performance metrics (latency_ms)
- [x] Helper function to sync geom on updates
- [x] Admin endpoint for manual sync
- [x] Ingest process updated to maintain geom

## API Documentation

The endpoint is automatically documented in FastAPI's interactive docs:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

Look for the "Location" tag in the API docs.

