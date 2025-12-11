-- Migration 006: Add search features (C1, C2, C5)
-- C1: Keyword search with trigram similarity
-- C2: PostGIS for geographic search
-- C5: Additional performance indexes

set search_path=app,public;

-- C1: Enable pg_trgm extension (if not already enabled)
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- C1: Add trigram index on description
CREATE INDEX IF NOT EXISTS idx_events_desc_trgm ON events USING gin (description gin_trgm_ops);

-- C2: Enable PostGIS extension
CREATE EXTENSION IF NOT EXISTS postgis;

-- C2: Add geometry column for location
ALTER TABLE events ADD COLUMN IF NOT EXISTS geom geometry(Point, 4326);

-- C2: Populate geom column from lat/lon
UPDATE events 
SET geom = ST_SetSRID(ST_MakePoint(lon, lat), 4326) 
WHERE geom IS NULL AND lat IS NOT NULL AND lon IS NOT NULL;

-- C2: Create spatial index for fast geographic queries
CREATE INDEX IF NOT EXISTS idx_events_geom ON events USING GIST (geom);

-- C5: Additional performance indexes
CREATE INDEX IF NOT EXISTS idx_events_start_time ON events (start_at);
CREATE INDEX IF NOT EXISTS idx_events_end_time ON events (end_at);

-- C5: Optional composite index for time-filtered geographic queries
-- Uncomment if needed for specific query patterns
-- CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_events_time_geom
--   ON events USING GIST (geom) WHERE start_at >= now() - interval '90 days';

