-- 011_llm.sql
set search_path=app,public;

ALTER TABLE events
  ADD COLUMN IF NOT EXISTS group_type TEXT,                    -- e.g., 'big_group','small_group','family','date_night','solo'
  ADD COLUMN IF NOT EXISTS group_type_confidence NUMERIC,      -- 0..1
  ADD COLUMN IF NOT EXISTS group_type_model TEXT,              -- e.g., 'gpt-4.1-mini-2025-09'
  ADD COLUMN IF NOT EXISTS group_type_updated_at TIMESTAMPTZ;  -- audit

CREATE TABLE IF NOT EXISTS event_cls_audit (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  event_id UUID NOT NULL,
  label TEXT NOT NULL,
  confidence NUMERIC,
  model TEXT,
  prompt_hash TEXT,
  created_at TIMESTAMPTZ DEFAULT now()
);

-- Optional: quick index if you’ll filter by type
CREATE INDEX IF NOT EXISTS idx_events_group_type ON events (group_type);
