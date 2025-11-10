-- Migration: Combine Arts and Arts & Theatre categories to map to same interest
-- This ensures both "Arts" and "Arts & Theatre" category events map to the "arts" interest

-- Update event_interests to map both Arts and Arts & Theatre categories to arts interest
-- First, clear existing mappings for Arts category events
DELETE FROM app.event_interests ei
USING app.events e
JOIN app.categories c ON c.id = e.category_id
WHERE ei.event_id = e.id AND c.name = 'Arts';

-- Re-insert with proper mapping (same as Arts & Theatre)
INSERT INTO app.event_interests (event_id, interest_id, weight)
SELECT
    e.id as event_id,
    i.id as interest_id,
    CASE
        WHEN i.slug = 'arts' THEN 1.0
        WHEN i.slug = 'social' THEN 0.7
        ELSE 0.0
    END as weight
FROM app.events e
JOIN app.categories c ON c.id = e.category_id
CROSS JOIN app.interests i
WHERE c.name = 'Arts'
  AND i.slug IN ('arts', 'social')
  AND CASE
      WHEN i.slug = 'arts' THEN 1.0
      WHEN i.slug = 'social' THEN 0.7
      ELSE 0.0
  END > 0;

-- Verify the mapping
SELECT 
    c.name as category_name,
    i.slug as interest_slug,
    i.name as interest_name,
    COUNT(DISTINCT ei.event_id) as event_count
FROM app.event_interests ei
JOIN app.events e ON e.id = ei.event_id
JOIN app.categories c ON c.id = e.category_id
JOIN app.interests i ON i.id = ei.interest_id
WHERE c.name IN ('Arts', 'Arts & Theatre')
  AND i.slug = 'arts'
GROUP BY c.name, i.slug, i.name
ORDER BY c.name;

