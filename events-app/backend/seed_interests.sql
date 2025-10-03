-- Seed core interests taxonomy
-- Idempotent: can be run multiple times safely
-- Creates 6 core interest categories with slugs

INSERT INTO app.interests (name, slug, description, icon, color) VALUES
    ('Music', 'music', 'Concerts, festivals, live music events, DJ sets, and musical performances', 'music', '#FF6B6B'),
    ('Arts', 'arts', 'Art galleries, museums, cultural events, exhibitions, and creative workshops', 'palette', '#4ECDC4'),
    ('Volunteering', 'volunteering', 'Community service, charity events, social impact, and volunteer opportunities', 'heart', '#45B7D1'),
    ('Tech', 'tech', 'Technology meetups, hackathons, conferences, coding workshops, and tech talks', 'laptop', '#96CEB4'),
    ('Social', 'social', 'Networking events, parties, social gatherings, meetups, and community building', 'users', '#FFEAA7'),
    ('Outdoors', 'outdoors', 'Hiking, sports, outdoor activities, nature events, and adventure experiences', 'mountain', '#DDA0DD')
ON CONFLICT (slug) DO NOTHING;

-- Verify the insert
SELECT
    COUNT(*) as total_interests,
    COUNT(CASE WHEN slug IN ('music', 'arts', 'volunteering', 'tech', 'social', 'outdoors') THEN 1 END) as core_interests
FROM app.interests;

