-- Use your dedicated schema from earlier
create schema if not exists app;
set search_path = app, public;

-- UUIDs
create extension if not exists pgcrypto;

-- Single table: events
create table if not exists events (
  id               uuid primary key default gen_random_uuid(),

  -- provider + external_id lets you dedupe without extra tables
  provider         text not null default 'eventbrite',
  external_id      text not null,

  title            text not null,
  description      text,
  start_at         timestamptz not null,
  end_at           timestamptz not null,
  url              text,

  -- keep money simple for now
  price            numeric(10,2),

  -- simple categorization and location, all flattened
  category         text,
  venue_name       text,
  address_line1    text,
  city             text,
  state            text,
  zip              text,
  lat              double precision,
  lon              double precision,

  organizer_name   text,
  organizer_email  text,

  created_at       timestamptz not null default now(),
  updated_at       timestamptz not null default now(),

  -- invariants
  check (start_at < end_at),
  unique (provider, external_id)
);

create index if not exists idx_events_start_at on events(start_at);
