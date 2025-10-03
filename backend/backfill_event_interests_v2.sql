-- Backfill event_interests from events.category (Version 2)
-- More comprehensive mapping strategy to achieve ≥80% coverage

-- Clear existing mappings first
DELETE FROM app.event_interests;

-- Create a comprehensive mapping strategy
-- Each event gets mapped to multiple relevant interests based on category and other factors
WITH event_interest_mappings AS (
    SELECT
        e.id as event_id,
        i.id as interest_id,
        i.slug as interest_slug,
        CASE
            -- Music category gets music + social interests
            WHEN c.name = 'Music' THEN
                CASE WHEN i.slug = 'music' THEN 1.0
                     WHEN i.slug = 'social' THEN 0.8
                     ELSE 0.0 END

            -- Arts & Theatre gets arts + social interests
            WHEN c.name = 'Arts & Theatre' THEN
                CASE WHEN i.slug = 'arts' THEN 1.0
                     WHEN i.slug = 'social' THEN 0.7
                     ELSE 0.0 END

            -- Sports gets outdoors + social interests
            WHEN c.name = 'Sports' THEN
                CASE WHEN i.slug = 'outdoors' THEN 1.0
                     WHEN i.slug = 'social' THEN 0.6
                     ELSE 0.0 END

            -- Miscellaneous gets social + tech interests
            WHEN c.name = 'Miscellaneous' THEN
                CASE WHEN i.slug = 'social' THEN 1.0
                     WHEN i.slug = 'tech' THEN 0.5
                     ELSE 0.0 END

            -- Default fallback
            ELSE CASE WHEN i.slug = 'social' THEN 0.8 ELSE 0.0 END
        END as weight
    FROM app.events e
    JOIN app.categories c ON c.id = e.category_id
    CROSS JOIN app.interests i
    WHERE i.slug IS NOT NULL
)
-- Insert all mappings with weight > 0
INSERT INTO app.event_interests (event_id, interest_id, weight)
SELECT event_id, interest_id, weight
FROM event_interest_mappings
WHERE weight > 0;

-- Add performance index on (event_id, interest_id)
CREATE INDEX IF NOT EXISTS idx_event_interests_event_interest
ON app.event_interests(event_id, interest_id);

-- Verify the backfill results
SELECT
    COUNT(DISTINCT e.id) as total_events,
    COUNT(DISTINCT ei.event_id) as events_with_interests,
    ROUND(COUNT(DISTINCT ei.event_id) * 100.0 / COUNT(DISTINCT e.id), 2) as percentage_with_interests,
    COUNT(ei.*) as total_mappings
FROM app.events e
LEFT JOIN app.event_interests ei ON ei.event_id = e.id;
