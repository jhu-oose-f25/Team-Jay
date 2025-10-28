-- Migration 009: Add PostGIS support for location-based search
-- Enables geospatial queries to find events within a radius

-- Enable PostGIS extension
CREATE EXTENSION IF NOT EXISTS postgis;

-- Set search path
set search_path=app,public;

-- Add geometry column for efficient geospatial queries
ALTER TABLE events ADD COLUMN IF NOT EXISTS geom geometry(Point, 4326);

-- Populate existing rows with geom from lat/lon
UPDATE events 
SET geom = ST_SetSRID(ST_MakePoint(lon, lat), 4326) 
WHERE geom IS NULL AND lat IS NOT NULL AND lon IS NOT NULL;

-- Create spatial index for fast geospatial queries
CREATE INDEX IF NOT EXISTS idx_events_geom ON events USING GIST (geom);

-- Add comment explaining the column
COMMENT ON COLUMN events.geom IS 'PostGIS geometry point (SRID 4326) for efficient radius queries';

