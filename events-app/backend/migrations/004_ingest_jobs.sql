-- Ingestion job tracking table
-- This table stores metadata about each ingestion job run

CREATE TABLE IF NOT EXISTS ingest_jobs (
    job_id VARCHAR(100) PRIMARY KEY,
    source VARCHAR(50) NOT NULL,
    start_time TIMESTAMP WITH TIME ZONE NOT NULL,
    end_time TIMESTAMP WITH TIME ZONE,
    status VARCHAR(20) DEFAULT 'running', -- running, completed, failed
    rows_inserted INTEGER DEFAULT 0,
    rows_updated INTEGER DEFAULT 0,
    rows_failed INTEGER DEFAULT 0,
    errors TEXT[], -- Array of error messages
    params JSONB, -- Job parameters (limit, since, dry_run, etc.)
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
    
    -- Constraints
    CONSTRAINT ingest_jobs_source_check CHECK (source IN ('ticketmaster', 'eventbrite', 'meetup', 'baltimore_city', 'university', 'jhu_events', 'baltimore_area_events'))
    CONSTRAINT ingest_jobs_status_check CHECK (status IN ('running', 'completed', 'failed'))
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_ingest_jobs_source ON ingest_jobs(source);
CREATE INDEX IF NOT EXISTS idx_ingest_jobs_start_time ON ingest_jobs(start_time);
CREATE INDEX IF NOT EXISTS idx_ingest_jobs_status ON ingest_jobs(status);
CREATE INDEX IF NOT EXISTS idx_ingest_jobs_created_at ON ingest_jobs(created_at);

-- Comments for documentation
COMMENT ON TABLE ingest_jobs IS 'Tracks ingestion job runs and their results';
COMMENT ON COLUMN ingest_jobs.job_id IS 'Unique identifier for the job run';
COMMENT ON COLUMN ingest_jobs.source IS 'Data source being ingested';
COMMENT ON COLUMN ingest_jobs.status IS 'Current status of the job';
COMMENT ON COLUMN ingest_jobs.params IS 'Job parameters (limit, since, dry_run, etc.)';
COMMENT ON COLUMN ingest_jobs.errors IS 'Array of error messages encountered';
