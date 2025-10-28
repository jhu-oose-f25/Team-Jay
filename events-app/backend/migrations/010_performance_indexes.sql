-- Migration 010: Performance indexes for search and filtering
-- Ensures fast query performance for common access patterns

set search_path=app,public;

-- Index on start_at for time-based queries (most common filter)
CREATE INDEX IF NOT EXISTS idx_events_start_at ON events (start_at);

-- Composite index for future events with geom (location-based search on upcoming events)
-- This is a partial index to keep it small and fast
CREATE INDEX IF NOT EXISTS idx_events_geom_future 
  ON events USING GIST (geom) 
  WHERE start_at > (now() - interval '7 days');

-- Index for date range queries
CREATE INDEX IF NOT EXISTS idx_events_date_range ON events (start_at, end_at);

-- Index on provider and external_id for ingest deduplication
-- (may already exist from earlier migrations, but ensuring it's here)
CREATE INDEX IF NOT EXISTS idx_events_provider_external 
  ON events (provider, external_id);

-- Index for category lookups
CREATE INDEX IF NOT EXISTS idx_events_category_id ON events (category_id)
  WHERE category_id IS NOT NULL;

-- Add comment explaining the indexing strategy
COMMENT ON INDEX idx_events_start_at IS 'Primary index for time-based event queries';
COMMENT ON INDEX idx_events_geom_future IS 'Partial spatial index for upcoming events (optimized for location search)';
COMMENT ON INDEX idx_events_date_range IS 'Composite index for date range overlap queries';

