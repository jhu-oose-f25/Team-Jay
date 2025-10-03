-- Backfill event_interests from events.category
-- Maps existing event categories to interest categories
-- Creates mapping with weight=1.0 and adds performance index

-- First, create the mapping table for category -> interest
-- This will map event categories to the closest matching interest
WITH category_mapping AS (
    SELECT
        c.name as category_name,
        i.id as interest_id,
        i.slug as interest_slug,
        CASE
            WHEN LOWER(c.name) LIKE '%music%' OR LOWER(c.name) LIKE '%concert%' THEN 'music'
            WHEN LOWER(c.name) LIKE '%art%' OR LOWER(c.name) LIKE '%theatre%' OR LOWER(c.name) LIKE '%theater%' THEN 'arts'
            WHEN LOWER(c.name) LIKE '%sport%' OR LOWER(c.name) LIKE '%fitness%' OR LOWER(c.name) LIKE '%outdoor%' THEN 'outdoors'
            WHEN LOWER(c.name) LIKE '%tech%' OR LOWER(c.name) LIKE '%computer%' THEN 'tech'
            WHEN LOWER(c.name) LIKE '%social%' OR LOWER(c.name) LIKE '%party%' THEN 'social'
            WHEN LOWER(c.name) LIKE '%volunteer%' OR LOWER(c.name) LIKE '%charity%' THEN 'volunteering'
            ELSE 'social' -- Default fallback
        END as mapped_slug
    FROM app.categories c
    CROSS JOIN app.interests i
    WHERE i.slug = CASE
        WHEN LOWER(c.name) LIKE '%music%' OR LOWER(c.name) LIKE '%concert%' THEN 'music'
        WHEN LOWER(c.name) LIKE '%art%' OR LOWER(c.name) LIKE '%theatre%' OR LOWER(c.name) LIKE '%theater%' THEN 'arts'
        WHEN LOWER(c.name) LIKE '%sport%' OR LOWER(c.name) LIKE '%fitness%' OR LOWER(c.name) LIKE '%outdoor%' THEN 'outdoors'
        WHEN LOWER(c.name) LIKE '%tech%' OR LOWER(c.name) LIKE '%computer%' THEN 'tech'
        WHEN LOWER(c.name) LIKE '%social%' OR LOWER(c.name) LIKE '%party%' THEN 'social'
        WHEN LOWER(c.name) LIKE '%volunteer%' OR LOWER(c.name) LIKE '%charity%' THEN 'volunteering'
        ELSE 'social'
    END
)
-- Insert event_interests with weight=1.0
INSERT INTO app.event_interests (event_id, interest_id, weight)
SELECT
    e.id as event_id,
    cm.interest_id,
    1.0 as weight
FROM app.events e
JOIN app.categories c ON c.id = e.category_id
JOIN category_mapping cm ON cm.category_name = c.name
ON CONFLICT (event_id, interest_id) DO UPDATE SET
    weight = EXCLUDED.weight,
    created_at = NOW();

-- Add performance index on (event_id, interest_id)
CREATE INDEX IF NOT EXISTS idx_event_interests_event_interest
ON app.event_interests(event_id, interest_id);

-- Verify the backfill results
SELECT
    COUNT(DISTINCT e.id) as total_events,
    COUNT(DISTINCT ei.event_id) as events_with_interests,
    ROUND(COUNT(DISTINCT ei.event_id) * 100.0 / COUNT(DISTINCT e.id), 2) as percentage_with_interests
FROM app.events e
LEFT JOIN app.event_interests ei ON ei.event_id = e.id;
