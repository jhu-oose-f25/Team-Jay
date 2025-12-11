-- Add noise_level column to events table
-- This stores the anticipated noise level of events (quiet, medium, loud)

set search_path=app,public;

-- Add noise_level column
ALTER TABLE events 
  ADD COLUMN IF NOT EXISTS noise_level VARCHAR(10) CHECK (noise_level IN ('quiet', 'medium', 'loud'));

-- Add confidence and model tracking for noise level classification
ALTER TABLE events
  ADD COLUMN IF NOT EXISTS noise_level_confidence DECIMAL(3,2),
  ADD COLUMN IF NOT EXISTS noise_level_model VARCHAR(50);

-- Create index for filtering by noise level
CREATE INDEX IF NOT EXISTS idx_events_noise_level ON events(noise_level);

-- Set default to 'medium' for existing events (will be reclassified later)
UPDATE events 
SET noise_level = 'medium' 
WHERE noise_level IS NULL;

