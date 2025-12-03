-- Migration: Add event reminders
-- This migration adds a table for users to set reminders for events

-- Create reminders table
CREATE TABLE IF NOT EXISTS app.reminders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id UUID NOT NULL REFERENCES app.profiles(id) ON DELETE CASCADE,
    event_id UUID NOT NULL REFERENCES app.events(id) ON DELETE CASCADE,
    reminder_minutes INTEGER NOT NULL DEFAULT 60 CHECK (reminder_minutes > 0),
    -- Reminder time calculated as: event.start_at - reminder_minutes
    notified BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(profile_id, event_id)
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_reminders_profile_id ON app.reminders(profile_id);
CREATE INDEX IF NOT EXISTS idx_reminders_event_id ON app.reminders(event_id);
CREATE INDEX IF NOT EXISTS idx_reminders_notified ON app.reminders(notified);
-- Index for finding reminders that need to be sent
CREATE INDEX IF NOT EXISTS idx_reminders_event_start ON app.reminders(event_id) 
    INCLUDE (reminder_minutes, notified, profile_id);

-- Add trigger for updated_at
CREATE TRIGGER update_reminders_updated_at 
    BEFORE UPDATE ON app.reminders 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- Add comments for documentation
COMMENT ON TABLE app.reminders IS 'User event reminders - notifications before events start';
COMMENT ON COLUMN app.reminders.reminder_minutes IS 'Minutes before event start time to send reminder (e.g., 60 = 1 hour before)';
COMMENT ON COLUMN app.reminders.notified IS 'Whether the reminder notification has been sent';

