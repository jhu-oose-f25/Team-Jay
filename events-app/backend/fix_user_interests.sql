-- Add weight column to user_interests table
ALTER TABLE app.user_interests ADD COLUMN IF NOT EXISTS weight DECIMAL(3,2) DEFAULT 1.0;

-- Add check constraint for weight
ALTER TABLE app.user_interests ADD CONSTRAINT user_interests_weight_check
    CHECK (weight >= 0 AND weight <= 1);

-- Update existing records to have weight 1.0
UPDATE app.user_interests SET weight = 1.0 WHERE weight IS NULL;

-- Create corrected vector views
CREATE OR REPLACE VIEW app.vw_user_interest_vec AS
SELECT
    ui.profile_id,
    jsonb_object_agg(i.slug, ui.weight ORDER BY i.slug) as interest_vector
FROM app.user_interests ui
JOIN app.interests i ON i.id = ui.interest_id
GROUP BY ui.profile_id;

CREATE OR REPLACE VIEW app.vw_event_interest_vec AS
SELECT
    ei.event_id,
    jsonb_object_agg(i.slug, ei.weight ORDER BY i.slug) as interest_vector
FROM app.event_interests ei
JOIN app.interests i ON i.id = ei.interest_id
GROUP BY ei.event_id;

-- Add comments for documentation
COMMENT ON VIEW app.vw_user_interest_vec IS 'User interest vectors as JSON objects with interest slugs as keys and weights as values';
COMMENT ON VIEW app.vw_event_interest_vec IS 'Event interest vectors as JSON objects with interest slugs as keys and weights as values';

-- Test with sample data
DO $$
DECLARE
    sample_profile_id UUID;
    music_interest_id UUID;
    arts_interest_id UUID;
    tech_interest_id UUID;
BEGIN
    -- Create a sample profile
    INSERT INTO app.profiles (user_id, email, username, first_name, last_name)
    VALUES ('test-user-123', 'test@example.com', 'testuser', 'Test', 'User')
    RETURNING id INTO sample_profile_id;

    -- Get interest IDs
    SELECT id INTO music_interest_id FROM app.interests WHERE slug = 'music';
    SELECT id INTO arts_interest_id FROM app.interests WHERE slug = 'arts';
    SELECT id INTO tech_interest_id FROM app.interests WHERE slug = 'tech';

    -- Create sample user interests with weights
    INSERT INTO app.user_interests (profile_id, interest_id, weight) VALUES
    (sample_profile_id, music_interest_id, 0.8),
    (sample_profile_id, arts_interest_id, 0.6),
    (sample_profile_id, tech_interest_id, 0.9)
    ON CONFLICT (profile_id, interest_id) DO UPDATE SET weight = EXCLUDED.weight;

    -- Create sample event interests for the first event
    INSERT INTO app.event_interests (event_id, interest_id, weight)
    SELECT
        (SELECT id FROM app.events LIMIT 1),
        interest_id,
        weight
    FROM (VALUES
        (music_interest_id, 0.7),
        (arts_interest_id, 0.5),
        (tech_interest_id, 0.3)
    ) AS t(interest_id, weight)
    ON CONFLICT (event_id, interest_id) DO UPDATE SET weight = EXCLUDED.weight;
END $$;
