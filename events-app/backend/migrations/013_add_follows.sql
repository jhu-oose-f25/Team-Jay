-- Migration: Create follows table for friend following functionality
-- This migration creates the social following system

-- Create follows table (many-to-many relationship between profiles)
CREATE TABLE IF NOT EXISTS app.follows (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    follower_id UUID NOT NULL REFERENCES app.profiles(id) ON DELETE CASCADE,
    following_id UUID NOT NULL REFERENCES app.profiles(id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(follower_id, following_id),
    CHECK(follower_id != following_id) -- Prevent self-following
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_follows_follower_id ON app.follows(follower_id);
CREATE INDEX IF NOT EXISTS idx_follows_following_id ON app.follows(following_id);

-- Add comment for documentation
COMMENT ON TABLE app.follows IS 'User following relationships (follower -> following)';
COMMENT ON COLUMN app.follows.follower_id IS 'Profile ID of the user who is following';
COMMENT ON COLUMN app.follows.following_id IS 'Profile ID of the user being followed';

