-- Migration 007: Add performance index for C4 ingest status endpoint
-- C4: Performance index for fast per-source aggregation queries

set search_path=app,public;

-- C4: Add index for fast source-based aggregation queries
CREATE INDEX IF NOT EXISTS idx_ingest_jobs_source_finished 
  ON ingest_jobs (source, end_time DESC NULLS LAST);

-- Add index for status filtering
CREATE INDEX IF NOT EXISTS idx_ingest_jobs_status_time 
  ON ingest_jobs (status, end_time DESC NULLS LAST);

