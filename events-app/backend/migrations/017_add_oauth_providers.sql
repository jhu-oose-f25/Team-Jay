-- Migration: Add OAuth provider support to profiles table
-- This migration adds fields to support Google, Facebook, and Apple sign-in

-- Add OAuth provider fields to profiles table
ALTER TABLE app.profiles 
ADD COLUMN IF NOT EXISTS provider VARCHAR(50), -- 'google', 'facebook', 'apple', or NULL for email/password
ADD COLUMN IF NOT EXISTS provider_id VARCHAR(255); -- Unique ID from OAuth provider

-- Create unique index for provider + provider_id combination
-- This ensures one account per provider
CREATE UNIQUE INDEX IF NOT EXISTS idx_profiles_provider_id 
ON app.profiles(provider, provider_id) 
WHERE provider IS NOT NULL AND provider_id IS NOT NULL;

-- Create index for faster lookups
CREATE INDEX IF NOT EXISTS idx_profiles_provider ON app.profiles(provider);

-- Add comment for documentation
COMMENT ON COLUMN app.profiles.provider IS 'OAuth provider name: google, facebook, apple, or NULL for email/password';
COMMENT ON COLUMN app.profiles.provider_id IS 'Unique identifier from OAuth provider';

