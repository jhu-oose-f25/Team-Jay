-- Backfill event_interests from events.category
-- Maps events.category → interest_id with weight=1.0
-- Handles both categorized and uncategorized events

-- Clear existing event_interests to allow re-running
DELETE FROM app.event_interests;

-- Create mapping for categorized events
WITH categorized_mappings AS (
    SELECT
        e.id as event_id,
        i.id as interest_id,
        1.0 as weight
    FROM app.events e
    JOIN app.categories c ON c.id = e.category_id
    JOIN app.interests i ON i.slug = CASE
        WHEN LOWER(c.name) LIKE '%music%' OR LOWER(c.name) LIKE '%concert%' OR LOWER(c.name) LIKE '%festival%' THEN 'music'
        WHEN LOWER(c.name) LIKE '%art%' OR LOWER(c.name) LIKE '%gallery%' OR LOWER(c.name) LIKE '%museum%' THEN 'arts'
        WHEN LOWER(c.name) LIKE '%volunteer%' OR LOWER(c.name) LIKE '%community%' OR LOWER(c.name) LIKE '%charity%' THEN 'volunteering'
        WHEN LOWER(c.name) LIKE '%tech%' OR LOWER(c.name) LIKE '%computer%' OR LOWER(c.name) LIKE '%software%' THEN 'tech'
        WHEN LOWER(c.name) LIKE '%social%' OR LOWER(c.name) LIKE '%networking%' OR LOWER(c.name) LIKE '%party%' THEN 'social'
        WHEN LOWER(c.name) LIKE '%outdoor%' OR LOWER(c.name) LIKE '%sport%' OR LOWER(c.name) LIKE '%nature%' THEN 'outdoors'
        ELSE 'social' -- Default fallback
    END
    WHERE e.category_id IS NOT NULL
),
-- Create mapping for uncategorized events (assign default interests)
uncategorized_mappings AS (
    SELECT
        e.id as event_id,
        i.id as interest_id,
        CASE
            WHEN i.slug = 'social' THEN 0.9
            WHEN i.slug = 'arts' THEN 0.6
            WHEN i.slug = 'music' THEN 0.5
            ELSE 0.0
        END as weight
    FROM app.events e
    CROSS JOIN app.interests i
    WHERE e.category_id IS NULL
    AND i.slug IN ('social', 'arts', 'music')
)
-- Insert all mappings
INSERT INTO app.event_interests (event_id, interest_id, weight)
SELECT event_id, interest_id, weight FROM categorized_mappings
UNION ALL
SELECT event_id, interest_id, weight FROM uncategorized_mappings
WHERE weight > 0;

-- Create index for performance
CREATE INDEX IF NOT EXISTS idx_event_interests_event_interest ON app.event_interests(event_id, interest_id);

-- Verify coverage: ≥80% of events get ≥1 interest
WITH event_coverage AS (
    SELECT
        COUNT(DISTINCT e.id) as total_events,
        COUNT(DISTINCT CASE WHEN ei.event_id IS NOT NULL THEN e.id END) as events_with_interests
    FROM app.events e
    LEFT JOIN app.event_interests ei ON ei.event_id = e.id
)
SELECT
    total_events,
    events_with_interests,
    ROUND((events_with_interests::DECIMAL / total_events * 100), 2) as coverage_percentage,
    CASE
        WHEN (events_with_interests::DECIMAL / total_events * 100) >= 80 THEN '✅ PASS: ≥80% coverage'
        ELSE '❌ FAIL: <80% coverage'
    END as status
FROM event_coverage;