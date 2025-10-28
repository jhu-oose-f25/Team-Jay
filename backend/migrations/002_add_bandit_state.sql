-- Migration: Create bandit_state table for multi-armed bandit algorithms
-- This table stores the state for Thompson sampling and other bandit algorithms

-- Create bandit_state table
CREATE TABLE IF NOT EXISTS app.bandit_state (
    profile_id UUID PRIMARY KEY REFERENCES app.profiles(id) ON DELETE CASCADE,
    dim INTEGER NOT NULL CHECK (dim > 0),
    A JSONB NOT NULL DEFAULT '{}',
    B JSONB NOT NULL DEFAULT '{}',
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create index for performance
CREATE INDEX IF NOT EXISTS idx_bandit_state_profile_id ON app.bandit_state(profile_id);
CREATE INDEX IF NOT EXISTS idx_bandit_state_updated_at ON app.bandit_state(updated_at);

-- Create trigger for updated_at
CREATE TRIGGER update_bandit_state_updated_at
    BEFORE UPDATE ON app.bandit_state
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Add comment for documentation
COMMENT ON TABLE app.bandit_state IS 'Multi-armed bandit algorithm state for personalized recommendations';
COMMENT ON COLUMN app.bandit_state.profile_id IS 'User profile identifier';
COMMENT ON COLUMN app.bandit_state.dim IS 'Dimension of the feature space';
COMMENT ON COLUMN app.bandit_state.A IS 'Matrix A for bandit algorithm (JSONB)';
COMMENT ON COLUMN app.bandit_state.B IS 'Vector B for bandit algorithm (JSONB)';

-- Test JSONB validation with sample insert
INSERT INTO app.bandit_state (profile_id, dim, A, B) VALUES (
    (SELECT id FROM app.profiles LIMIT 1),
    3,
    '{"matrix": [[1, 0, 0], [0, 1, 0], [0, 0, 1]], "type": "identity"}'::jsonb,
    '{"vector": [0.5, 0.3, 0.2], "norm": 0.62}'::jsonb
) ON CONFLICT (profile_id) DO NOTHING;

-- Verify table exists and has correct structure
SELECT
    column_name,
    data_type,
    is_nullable,
    column_default
FROM information_schema.columns
WHERE table_schema = 'app'
AND table_name = 'bandit_state'
ORDER BY ordinal_position;
