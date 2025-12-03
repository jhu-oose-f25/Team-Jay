-- Migration: align feedback table with API expectations
SET search_path = app, public;

-- Rename legacy comment column if present so we don't lose existing data
DO
$$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = 'app'
          AND table_name = 'feedback'
          AND column_name = 'comment'
    ) THEN
        ALTER TABLE app.feedback
            RENAME COLUMN comment TO review_text;
    END IF;
END
$$;

-- Ensure the descriptive columns exist (safe to run multiple times)
ALTER TABLE app.feedback
    ADD COLUMN IF NOT EXISTS review_text TEXT,
    ADD COLUMN IF NOT EXISTS would_recommend BOOLEAN;

COMMENT ON COLUMN app.feedback.review_text IS 'Optional free-form feedback from the user';
COMMENT ON COLUMN app.feedback.would_recommend IS 'Whether the user would recommend the event';
