set search_path=app,public;

-- 1) categories table
create table if not exists categories (
  id bigserial primary key,
  slug text unique,
  name text unique not null
);

-- 2) events.category_id fk
alter table events
  add column if not exists category_id bigint references categories(id);

-- 3) seed categories from existing events.category
insert into categories (slug, name)
select lower(regexp_replace(trim(category), '\s+', '-')) as slug,
       trim(category) as name
from events
where category is not null and trim(category) <> ''
group by 1,2
on conflict (name) do nothing;

-- 4) backfill events.category_id
update events e
set category_id = c.id
from categories c
where c.name = trim(e.category)
  and (e.category_id is distinct from c.id);

-- 5) index for fast filtering
create index if not exists idx_events_category_id on events(category_id);
