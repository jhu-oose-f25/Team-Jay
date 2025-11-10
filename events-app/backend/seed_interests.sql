-- Seed interests taxonomy with core categories
-- This script is idempotent - safe to run multiple times

-- Insert core interest categories with slugs
INSERT INTO app.interests (name, slug, description, icon, color) VALUES
('Music', 'music', 'Concerts, festivals, and musical events', '🎵', '#FF6B6B'),
('Arts & Theatre', 'arts', 'Art exhibitions, galleries, theatre, and cultural events', '🎭', '#4ECDC4'),
('Volunteering', 'volunteering', 'Community service and volunteer opportunities', '🤝', '#45B7D1'),
('Tech', 'tech', 'Technology meetups, conferences, and workshops', '💻', '#96CEB4'),
('Social', 'social', 'Networking events, parties, and social gatherings', '👥', '#FFEAA7'),
('Outdoors', 'outdoors', 'Outdoor activities, sports, and nature events', '🌲', '#DDA0DD')
ON CONFLICT (slug) DO NOTHING;

-- Verify we have at least 6 interests
SELECT
    COUNT(*) as total_interests,
    CASE
        WHEN COUNT(*) >= 6 THEN '✅ PASS: ≥6 interests seeded'
        ELSE '❌ FAIL: <6 interests'
    END as status
FROM app.interests;