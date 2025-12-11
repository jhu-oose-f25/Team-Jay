-- Migration: Add bookmarks and attendance tracking
-- This migration adds tables for users to bookmark events and track attendance

-- Create bookmarks table
CREATE TABLE IF NOT EXISTS app.bookmarks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    profile_id UUID NOT NULL REFERENCES app.profiles(id) ON DELETE CASCADE,
    event_id UUID NOT NULL REFERENCES app.events(id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(profile_id, event_id)
);

-- Create attendance table
CREATE TABLE IF NOT EXISTS app.attendance (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    profile_id UUID NOT NULL REFERENCES app.profiles(id) ON DELETE CASCADE,
    event_id UUID NOT NULL REFERENCES app.events(id) ON DELETE CASCADE,
    status VARCHAR(20) NOT NULL DEFAULT 'interested' CHECK (status IN ('interested', 'attending', 'attended')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(profile_id, event_id)
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_bookmarks_profile_id ON app.bookmarks(profile_id);
CREATE INDEX IF NOT EXISTS idx_bookmarks_event_id ON app.bookmarks(event_id);
CREATE INDEX IF NOT EXISTS idx_attendance_profile_id ON app.attendance(profile_id);
CREATE INDEX IF NOT EXISTS idx_attendance_event_id ON app.attendance(event_id);
CREATE INDEX IF NOT EXISTS idx_attendance_status ON app.attendance(status);

-- Add trigger for updated_at
CREATE TRIGGER update_attendance_updated_at BEFORE UPDATE ON app.attendance FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Add comments for documentation
COMMENT ON TABLE app.bookmarks IS 'User bookmarked/saved events';
COMMENT ON TABLE app.attendance IS 'User event attendance tracking (interested, attending, attended)';
COMMENT ON COLUMN app.attendance.status IS 'Status: interested (planning to go), attending (confirmed), attended (past event)';

