-- Staging table for ingestion results
-- This table stores events from various sources before they're processed into the main events table

CREATE TABLE IF NOT EXISTS staging_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source VARCHAR(50) NOT NULL,
    external_id VARCHAR(255),
    title VARCHAR(500) NOT NULL,
    description TEXT,
    start_at TIMESTAMP WITH TIME ZONE NOT NULL,
    end_at TIMESTAMP WITH TIME ZONE,
    url TEXT,
    venue_name VARCHAR(255),
    venue_address TEXT,
    city VARCHAR(100),
    state VARCHAR(10),
    country VARCHAR(50) DEFAULT 'US',
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    distance_mi DECIMAL(8, 2),
    category VARCHAR(100),
    subcategory VARCHAR(100),
    price_min DECIMAL(10, 2),
    price_max DECIMAL(10, 2),
    currency VARCHAR(3) DEFAULT 'USD',
    organizer_name VARCHAR(255),
    organizer_url TEXT,
    image_url TEXT,
    tags TEXT[], -- Array of tags
    raw_data JSONB, -- Store original data for debugging
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    processed_at TIMESTAMP WITH TIME ZONE,
    processing_status VARCHAR(20) DEFAULT 'pending' -- pending, processed, failed
    
    -- Constraints
    CONSTRAINT staging_events_source_check CHECK (source IN ('ticketmaster', 'eventbrite', 'baltimore_city', 'university', 'jhu_events', 'baltimore_area_events'))
    CONSTRAINT staging_events_status_check CHECK (processing_status IN ('pending', 'processed', 'failed'))
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_staging_events_source ON staging_events(source);
CREATE INDEX IF NOT EXISTS idx_staging_events_external_id ON staging_events(source, external_id);
CREATE INDEX IF NOT EXISTS idx_staging_events_start_at ON staging_events(start_at);
CREATE INDEX IF NOT EXISTS idx_staging_events_city ON staging_events(city);
CREATE INDEX IF NOT EXISTS idx_staging_events_status ON staging_events(processing_status);
CREATE INDEX IF NOT EXISTS idx_staging_events_created_at ON staging_events(created_at);

-- Comments for documentation
COMMENT ON TABLE staging_events IS 'Staging table for events from various ingestion sources';
COMMENT ON COLUMN staging_events.source IS 'Source system (ticketmaster, eventbrite, etc.)';
COMMENT ON COLUMN staging_events.external_id IS 'ID from the external system';
COMMENT ON COLUMN staging_events.raw_data IS 'Original data from source for debugging';
COMMENT ON COLUMN staging_events.processing_status IS 'Status of processing into main events table';

