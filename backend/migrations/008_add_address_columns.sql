-- Migration 008: Add address columns for C0 baseline
set search_path=app,public;

-- Add street column (alias for address_line1)
ALTER TABLE events ADD COLUMN IF NOT EXISTS street TEXT;

-- Add postal_code column (alias for zip)
ALTER TABLE events ADD COLUMN IF NOT EXISTS postal_code TEXT;

-- Add formatted_address for display purposes
ALTER TABLE events ADD COLUMN IF NOT EXISTS formatted_address TEXT;

-- Backfill street from address_line1
UPDATE events SET street = address_line1 WHERE street IS NULL AND address_line1 IS NOT NULL;

-- Backfill postal_code from zip
UPDATE events SET postal_code = zip WHERE postal_code IS NULL AND zip IS NOT NULL;

-- Generate formatted addresses where possible
UPDATE events 
SET formatted_address = CONCAT_WS(', ',
    NULLIF(venue_name, ''),
    NULLIF(COALESCE(street, address_line1), ''),
    NULLIF(city, ''),
    NULLIF(state, ''),
    NULLIF(COALESCE(postal_code, zip), '')
)
WHERE formatted_address IS NULL 
  AND (venue_name IS NOT NULL OR street IS NOT NULL OR address_line1 IS NOT NULL);

