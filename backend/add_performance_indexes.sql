-- Add join indexes for hot paths
-- Optimizes queries for user interests, event interests, and feedback

-- Indexes for user_interests table
CREATE INDEX IF NOT EXISTS idx_user_interests_profile_id ON app.user_interests(profile_id);
CREATE INDEX IF NOT EXISTS idx_user_interests_interest_id ON app.user_interests(interest_id);

-- Indexes for event_interests table
CREATE INDEX IF NOT EXISTS idx_event_interests_event_id ON app.event_interests(event_id);
CREATE INDEX IF NOT EXISTS idx_event_interests_interest_id ON app.event_interests(interest_id);
CREATE INDEX IF NOT EXISTS idx_event_interests_event_interest ON app.event_interests(event_id, interest_id);

-- Indexes for feedback table
CREATE INDEX IF NOT EXISTS idx_feedback_profile_id ON app.feedback(profile_id);
CREATE INDEX IF NOT EXISTS idx_feedback_event_id ON app.feedback(event_id);
CREATE INDEX IF NOT EXISTS idx_feedback_profile_event ON app.feedback(profile_id, event_id);

-- Composite indexes for common query patterns
CREATE INDEX IF NOT EXISTS idx_user_interests_profile_weight ON app.user_interests(profile_id, weight);
CREATE INDEX IF NOT EXISTS idx_event_interests_interest_weight ON app.event_interests(interest_id, weight);

-- Verify indexes exist
SELECT
    schemaname,
    tablename,
    indexname,
    indexdef
FROM pg_indexes
WHERE schemaname = 'app'
AND tablename IN ('user_interests', 'event_interests', 'feedback')
ORDER BY tablename, indexname;
