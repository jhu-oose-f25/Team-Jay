-- Migration: Add follow requests system with approval
-- This migration adds a follow_requests table and modifies the follows table

-- Create follow_requests table for pending follow requests
CREATE TABLE IF NOT EXISTS app.follow_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    requester_id UUID NOT NULL REFERENCES app.profiles(id) ON DELETE CASCADE,
    target_id UUID NOT NULL REFERENCES app.profiles(id) ON DELETE CASCADE,
    status VARCHAR(20) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(requester_id, target_id),
    CHECK(requester_id != target_id) -- Prevent self-requests
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_follow_requests_requester ON app.follow_requests(requester_id);
CREATE INDEX IF NOT EXISTS idx_follow_requests_target ON app.follow_requests(target_id);
CREATE INDEX IF NOT EXISTS idx_follow_requests_status ON app.follow_requests(status);

-- Add status column to follows table to track if it was from an approved request
-- This helps with migration - existing follows are considered approved
ALTER TABLE app.follows ADD COLUMN IF NOT EXISTS status VARCHAR(20) DEFAULT 'approved' CHECK (status IN ('approved', 'direct'));
ALTER TABLE app.follows ADD COLUMN IF NOT EXISTS created_from_request_id UUID REFERENCES app.follow_requests(id) ON DELETE SET NULL;

-- Add comments for documentation
COMMENT ON TABLE app.follow_requests IS 'Follow requests that require approval before becoming follows';
COMMENT ON COLUMN app.follow_requests.requester_id IS 'Profile ID of the user making the request';
COMMENT ON COLUMN app.follow_requests.target_id IS 'Profile ID of the user receiving the request';
COMMENT ON COLUMN app.follow_requests.status IS 'Request status: pending, approved, or rejected';



