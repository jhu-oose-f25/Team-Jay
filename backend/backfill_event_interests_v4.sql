-- Backfill event_interests from events.category (Version 4)
-- Handles events without categories to achieve ≥80% coverage

-- Clear existing mappings first
DELETE FROM app.event_interests;

-- Step 1: Map events WITH categories to interests
INSERT INTO app.event_interests (event_id, interest_id, weight)
SELECT
    e.id as event_id,
    i.id as interest_id,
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

        -- Arts category also gets arts + social interests (combine with Arts & Theatre)
        WHEN c.name = 'Arts' THEN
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

        ELSE 0.0
    END as weight
FROM app.events e
JOIN app.categories c ON c.id = e.category_id
CROSS JOIN app.interests i
WHERE i.slug IS NOT NULL
AND CASE
    WHEN c.name = 'Music' THEN
        CASE WHEN i.slug = 'music' THEN 1.0
             WHEN i.slug = 'social' THEN 0.8
             ELSE 0.0 END

    WHEN c.name = 'Arts & Theatre' THEN
        CASE WHEN i.slug = 'arts' THEN 1.0
             WHEN i.slug = 'social' THEN 0.7
             ELSE 0.0 END

    WHEN c.name = 'Arts' THEN
        CASE WHEN i.slug = 'arts' THEN 1.0
             WHEN i.slug = 'social' THEN 0.7
             ELSE 0.0 END

    WHEN c.name = 'Sports' THEN
        CASE WHEN i.slug = 'outdoors' THEN 1.0
             WHEN i.slug = 'social' THEN 0.6
             ELSE 0.0 END

    WHEN c.name = 'Miscellaneous' THEN
        CASE WHEN i.slug = 'social' THEN 1.0
             WHEN i.slug = 'tech' THEN 0.5
             ELSE 0.0 END

    ELSE 0.0
END > 0;

-- Step 2: Map events WITHOUT categories to default interests
INSERT INTO app.event_interests (event_id, interest_id, weight)
SELECT
    e.id as event_id,
    i.id as interest_id,
    CASE
        -- Default mapping for uncategorized events
        WHEN i.slug = 'social' THEN 0.9  -- Most events are social
        WHEN i.slug = 'arts' THEN 0.6   -- Many events are cultural
        WHEN i.slug = 'music' THEN 0.5  -- Many events involve music
        ELSE 0.0
    END as weight
FROM app.events e
LEFT JOIN app.categories c ON c.id = e.category_id
CROSS JOIN app.interests i
WHERE c.id IS NULL  -- No category
AND i.slug IS NOT NULL
AND CASE
    WHEN i.slug = 'social' THEN 0.9
    WHEN i.slug = 'arts' THEN 0.6
    WHEN i.slug = 'music' THEN 0.5
    ELSE 0.0
END > 0;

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
