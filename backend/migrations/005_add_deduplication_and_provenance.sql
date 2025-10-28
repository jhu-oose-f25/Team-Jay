-- Enable trigram similarity for duplicate detection
create extension if not exists pg_trgm;


alter table if exists app.events add column if not exists canonical_event_id uuid references app.events(id) on delete set null;
alter table if exists app.events add column if not exists fetched_at timestamptz default now();
alter table if exists app.events add column if not exists last_seen timestamptz default now();


create table if not exists app.event_aliases (
  id uuid primary key default gen_random_uuid(),
  canonical_event_id uuid not null references app.events(id) on delete cascade,
  source_event_id text not null,
  source text not null,
  created_at timestamptz not null default now(),
  
  unique (source, source_event_id)
);

create index if not exists idx_events_title_trgm on app.events using gin(title gin_trgm_ops);

create index if not exists idx_events_canonical_id on app.events(canonical_event_id);

create index if not exists idx_events_source on app.events(provider, external_id);

create index if not exists idx_aliases_canonical on app.event_aliases(canonical_event_id);
create index if not exists idx_aliases_source on app.event_aliases(source, source_event_id);
