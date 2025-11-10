-- Migration: Create profiles, interests, user_interests, event_interests, feedback tables
-- This migration creates the user management and personalization system

-- Enable UUID extension if not already enabled
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create profiles table
CREATE TABLE IF NOT EXISTS app.profiles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id VARCHAR(255) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    username VARCHAR(100) UNIQUE NOT NULL,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    bio TEXT,
    avatar_url VARCHAR(500),
    location VARCHAR(255),
    timezone VARCHAR(50) DEFAULT 'America/New_York',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create interests table
CREATE TABLE IF NOT EXISTS app.interests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) UNIQUE NOT NULL,
    slug VARCHAR(100) UNIQUE NOT NULL,
    description TEXT,
    icon VARCHAR(50),
    color VARCHAR(7), -- Hex color code
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create user_interests table (many-to-many relationship)
CREATE TABLE IF NOT EXISTS app.user_interests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    profile_id UUID NOT NULL REFERENCES app.profiles(id) ON DELETE CASCADE,
    interest_id UUID NOT NULL REFERENCES app.interests(id) ON DELETE CASCADE,
    weight DECIMAL(3,2) DEFAULT 1.0 CHECK (weight >= 0 AND weight <= 1),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(profile_id, interest_id)
);

-- Create event_interests table (many-to-many relationship)
CREATE TABLE IF NOT EXISTS app.event_interests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    event_id UUID NOT NULL REFERENCES app.events(id) ON DELETE CASCADE,
    interest_id UUID NOT NULL REFERENCES app.interests(id) ON DELETE CASCADE,
    weight DECIMAL(3,2) DEFAULT 1.0 CHECK (weight >= 0 AND weight <= 1),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(event_id, interest_id)
);

-- Create feedback table
CREATE TABLE IF NOT EXISTS app.feedback (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    profile_id UUID NOT NULL REFERENCES app.profiles(id) ON DELETE CASCADE,
    event_id UUID NOT NULL REFERENCES app.events(id) ON DELETE CASCADE,
    rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
    comment TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(profile_id, event_id)
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_profiles_user_id ON app.profiles(user_id);
CREATE INDEX IF NOT EXISTS idx_profiles_email ON app.profiles(email);
CREATE INDEX IF NOT EXISTS idx_profiles_username ON app.profiles(username);
CREATE INDEX IF NOT EXISTS idx_interests_slug ON app.interests(slug);
CREATE INDEX IF NOT EXISTS idx_user_interests_profile_id ON app.user_interests(profile_id);
CREATE INDEX IF NOT EXISTS idx_user_interests_interest_id ON app.user_interests(interest_id);
CREATE INDEX IF NOT EXISTS idx_event_interests_event_id ON app.event_interests(event_id);
CREATE INDEX IF NOT EXISTS idx_event_interests_interest_id ON app.event_interests(interest_id);
CREATE INDEX IF NOT EXISTS idx_feedback_profile_id ON app.feedback(profile_id);
CREATE INDEX IF NOT EXISTS idx_feedback_event_id ON app.feedback(event_id);

-- Create function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create triggers for updated_at
CREATE TRIGGER update_profiles_updated_at BEFORE UPDATE ON app.profiles FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_interests_updated_at BEFORE UPDATE ON app.interests FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_user_interests_updated_at BEFORE UPDATE ON app.user_interests FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_event_interests_updated_at BEFORE UPDATE ON app.event_interests FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_feedback_updated_at BEFORE UPDATE ON app.feedback FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Insert default interests
INSERT INTO app.interests (name, slug, description, icon, color) VALUES
('Music', 'music', 'Concerts, festivals, and musical events', '🎵', '#FF6B6B'),
('Arts & Theatre', 'arts', 'Art exhibitions, galleries, theatre, and cultural events', '🎭', '#4ECDC4'),
('Volunteering', 'volunteering', 'Community service and volunteer opportunities', '🤝', '#45B7D1'),
('Tech', 'tech', 'Technology meetups, conferences, and workshops', '💻', '#96CEB4'),
('Social', 'social', 'Networking events, parties, and social gatherings', '👥', '#FFEAA7'),
('Outdoors', 'outdoors', 'Outdoor activities, sports, and nature events', '🌲', '#DDA0DD')
ON CONFLICT (slug) DO NOTHING;

-- Add comments for documentation
COMMENT ON TABLE app.profiles IS 'User profiles with personal information and preferences';
COMMENT ON TABLE app.interests IS 'Interest categories for personalization';
COMMENT ON TABLE app.user_interests IS 'User interest preferences with weights';
COMMENT ON TABLE app.event_interests IS 'Event interest tags with weights';
COMMENT ON TABLE app.feedback IS 'User feedback and ratings for events';

COMMENT ON COLUMN app.profiles.user_id IS 'External user identifier (e.g., from auth system)';
COMMENT ON COLUMN app.user_interests.weight IS 'Preference weight (0.0 to 1.0)';
COMMENT ON COLUMN app.event_interests.weight IS 'Relevance weight (0.0 to 1.0)';
COMMENT ON COLUMN app.feedback.rating IS 'User rating from 1 to 5 stars';