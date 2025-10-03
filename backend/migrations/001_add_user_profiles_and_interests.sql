-- Migration: Add user profiles, interests, and feedback system
-- Created: 2024-12-19
-- Description: Creates tables for user profiles, interests, event interests, and feedback

-- Create profiles table
CREATE TABLE IF NOT EXISTS app.profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL UNIQUE,
    username VARCHAR(50) UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    bio TEXT,
    avatar_url VARCHAR(500),
    location VARCHAR(100),
    timezone VARCHAR(50) DEFAULT 'America/New_York',
    email_verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create interests table (categories that users can be interested in)
CREATE TABLE IF NOT EXISTS app.interests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    icon VARCHAR(50), -- e.g., 'music', 'art', 'sports'
    color VARCHAR(7), -- hex color code
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create user_interests junction table (many-to-many between profiles and interests)
CREATE TABLE IF NOT EXISTS app.user_interests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id UUID NOT NULL REFERENCES app.profiles(id) ON DELETE CASCADE,
    interest_id UUID NOT NULL REFERENCES app.interests(id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(profile_id, interest_id)
);

-- Create event_interests junction table (many-to-many between events and interests)
CREATE TABLE IF NOT EXISTS app.event_interests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_id UUID NOT NULL REFERENCES app.events(id) ON DELETE CASCADE,
    interest_id UUID NOT NULL REFERENCES app.interests(id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(event_id, interest_id)
);

-- Create feedback table for user ratings and reviews
CREATE TABLE IF NOT EXISTS app.feedback (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id UUID NOT NULL REFERENCES app.profiles(id) ON DELETE CASCADE,
    event_id UUID NOT NULL REFERENCES app.events(id) ON DELETE CASCADE,
    rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
    review_text TEXT,
    would_recommend BOOLEAN,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(profile_id, event_id) -- One feedback per user per event
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_profiles_user_id ON app.profiles(user_id);
CREATE INDEX IF NOT EXISTS idx_profiles_email ON app.profiles(email);
CREATE INDEX IF NOT EXISTS idx_profiles_username ON app.profiles(username);

CREATE INDEX IF NOT EXISTS idx_user_interests_profile_id ON app.user_interests(profile_id);
CREATE INDEX IF NOT EXISTS idx_user_interests_interest_id ON app.user_interests(interest_id);

CREATE INDEX IF NOT EXISTS idx_event_interests_event_id ON app.event_interests(event_id);
CREATE INDEX IF NOT EXISTS idx_event_interests_interest_id ON app.event_interests(interest_id);

CREATE INDEX IF NOT EXISTS idx_feedback_profile_id ON app.feedback(profile_id);
CREATE INDEX IF NOT EXISTS idx_feedback_event_id ON app.feedback(event_id);
CREATE INDEX IF NOT EXISTS idx_feedback_rating ON app.feedback(rating);
CREATE INDEX IF NOT EXISTS idx_feedback_created_at ON app.feedback(created_at);

-- Insert default interests
INSERT INTO app.interests (name, description, icon, color) VALUES
    ('Music', 'Concerts, festivals, live music events', 'music', '#FF6B6B'),
    ('Arts', 'Art galleries, museums, cultural events', 'palette', '#4ECDC4'),
    ('Volunteering', 'Community service, charity events', 'heart', '#45B7D1'),
    ('Tech', 'Technology meetups, hackathons, conferences', 'laptop', '#96CEB4'),
    ('Social', 'Networking, parties, social gatherings', 'users', '#FFEAA7'),
    ('Outdoors', 'Hiking, sports, outdoor activities', 'mountain', '#DDA0DD'),
    ('Food & Drink', 'Restaurants, food festivals, wine tastings', 'utensils', '#98D8C8'),
    ('Education', 'Workshops, lectures, educational events', 'book', '#F7DC6F'),
    ('Fitness', 'Gym classes, marathons, fitness events', 'activity', '#BB8FCE'),
    ('Entertainment', 'Comedy shows, theater, movies', 'film', '#85C1E9')
ON CONFLICT (name) DO NOTHING;

-- Create function to update updated_at timestamp
CREATE OR REPLACE FUNCTION app.update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create triggers to automatically update updated_at
CREATE TRIGGER update_profiles_updated_at
    BEFORE UPDATE ON app.profiles
    FOR EACH ROW EXECUTE FUNCTION app.update_updated_at_column();

CREATE TRIGGER update_interests_updated_at
    BEFORE UPDATE ON app.interests
    FOR EACH ROW EXECUTE FUNCTION app.update_updated_at_column();

CREATE TRIGGER update_feedback_updated_at
    BEFORE UPDATE ON app.feedback
    FOR EACH ROW EXECUTE FUNCTION app.update_updated_at_column();

-- Add comments for documentation
COMMENT ON TABLE app.profiles IS 'User profiles with personal information and preferences';
COMMENT ON TABLE app.interests IS 'Interest categories that users and events can be associated with';
COMMENT ON TABLE app.user_interests IS 'Junction table linking users to their interests';
COMMENT ON TABLE app.event_interests IS 'Junction table linking events to relevant interest categories';
COMMENT ON TABLE app.feedback IS 'User ratings and reviews for events';

COMMENT ON COLUMN app.profiles.user_id IS 'External user ID from authentication system';
COMMENT ON COLUMN app.profiles.email_verified IS 'Whether the user has verified their email address';
COMMENT ON COLUMN app.feedback.rating IS 'User rating from 1 to 5 stars';
COMMENT ON COLUMN app.feedback.would_recommend IS 'Whether the user would recommend this event to others';

