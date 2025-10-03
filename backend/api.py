if from datetime import datetime
from typing import Optional, List
from fastapi import FastAPI, Query
from pydantic import BaseModel
from sqlalchemy import text
from db_simple import run_sql
from fastapi.middleware.cors import CORSMiddleware
from uuid import UUID


app = FastAPI(title="Baltimore Events API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# JHU anchor
DEFAULT_LAT, DEFAULT_LON = 39.3302, -76.6219

class EventOut(BaseModel):
    id: UUID
    title: str
    start_at: datetime
    end_at: datetime
    url: Optional[str] = None
    category: Optional[str] = None
    venue_name: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    distance_mi: Optional[float] = None
    score: float

class EventsResponse(BaseModel):
    items: List[EventOut]
    total: int
    page: int
    page_size: int
    total_pages: int

@app.get("/healthz")
def healthz():
    # simple DB ping
    try:
        run_sql("select 1")
        return {"ok": True}
    except Exception as e:
        return {"ok": False, "error": str(e)}

def get_sql_query(rank_by: str) -> str:
    base_sql = """
with base as (
  select
    e.id, e.title, e.start_at, e.end_at, e.url,
    c.name as category, e.venue_name, e.city, e.state,
    case
      when e.lat is not null and e.lon is not null then
        2 * 3958.7613 * asin(sqrt(
          pow(sin(radians((:lat - e.lat) / 2)),2) +
          cos(radians(e.lat)) * cos(radians(:lat)) *
          pow(sin(radians((:lon - e.lon) / 2)),2)
        ))
      else null
    end as distance_mi,
    1.0 / (1.0 + greatest(extract(epoch from (e.start_at - now())) / 3600.0, 0)) as recency_score,
    random() as pop
  from app.events e
  left join app.categories c on c.id = e.category_id
  where e.start_at >= coalesce(:start_at, now() - interval '1 day')
    and e.end_at   <= coalesce(:end_at,   now() + interval '180 days')
    and (:category is null or c.name ilike :category)
)
select
  id, title, start_at, end_at, url, category, venue_name, city, state,
  distance_mi,
  (0.7 * recency_score + 0.3 * pop) as score
from base
where (:max_distance is null or distance_mi is null or distance_mi <= :max_distance)
"""

    # Add ordering based on rank_by parameter
    if rank_by == "date_asc":
        order_clause = "order by start_at asc"
    elif rank_by == "date_desc":
        order_clause = "order by start_at desc"
    elif rank_by == "distance":
        order_clause = "order by distance_mi asc nulls last"
    elif rank_by == "title_asc":
        order_clause = "order by title asc"
    elif rank_by == "title_desc":
        order_clause = "order by title desc"
    else:  # default to score
        order_clause = "order by score desc"

    return base_sql + order_clause + "\nlimit :limit offset :offset"

def get_total_count(params: dict, rank_by: str) -> int:
    """Get the total count of events matching the filters"""
    # Create a count query without pagination
    count_sql = f"""
    with base as (
      select
        e.id, e.title, e.start_at, e.end_at, e.url,
        c.name as category, e.venue_name, e.city, e.state,
        case
          when e.lat is not null and e.lon is not null then
            2 * 3958.7613 * asin(sqrt(
              pow(sin(radians((:lat - e.lat) / 2)),2) +
              cos(radians(e.lat)) * cos(radians(:lat)) *
              pow(sin(radians((:lon - e.lon) / 2)),2)
            ))
          else null
        end as distance_mi,
        1.0 / (1.0 + greatest(extract(epoch from (e.start_at - now())) / 3600.0, 0)) as recency_score,
        random() as pop
      from app.events e
      left join app.categories c on c.id = e.category_id
      where e.start_at >= coalesce(:start_at, now() - interval '1 day')
        and e.end_at   <= coalesce(:end_at,   now() + interval '180 days')
        and (:category is null or c.name ilike :category)
    )
    select count(*) as total
    from base
    where (:max_distance is null or distance_mi is null or distance_mi <= :max_distance)
    """

    result = run_sql(text(count_sql), params)
    row = result.first()
    return row[0] if row else 0

@app.get("/events", response_model=EventsResponse)
def list_events(
    date_start: Optional[datetime] = Query(None),
    date_end:   Optional[datetime] = Query(None),
    category:   Optional[str]      = Query(None, description="case-insensitive, partial ok"),
    lat:        float              = Query(DEFAULT_LAT),
    lon:        float              = Query(DEFAULT_LON),
    distance_mi:Optional[int]      = Query(None, ge=0),
    page:       int                = Query(1, ge=1),
    page_size:  int                = Query(20, ge=1, le=100),
    rank_by:    str                = Query("score", description="Ranking method: 'score', 'date_asc', 'date_desc', 'distance', 'title_asc', 'title_desc'")
):
    params = {
        "start_at": date_start,
        "end_at": date_end,
        "category": f"%{category}%" if category else None,
        "lat": lat,
        "lon": lon,
        "max_distance": distance_mi,
        "limit": page_size,
        "offset": (page - 1) * page_size
    }

    # Get the total count first
    total_count = get_total_count(params, rank_by)

    # Get the appropriate SQL query based on ranking method
    sql_query = get_sql_query(rank_by)
    result = run_sql(text(sql_query), params)
    rows = result.fetchall()

    # Calculate total pages
    total_pages = (total_count + page_size - 1) // page_size  # Ceiling division

    events = [
        EventOut(
            id=r["id"],
            title=r["title"],
            start_at=r["start_at"],
            end_at=r["end_at"],
            url=r["url"],
            category=r["category"],
            venue_name=r["venue_name"],
            city=r["city"],
            state=r["state"],
            distance_mi=float(r["distance_mi"]) if r["distance_mi"] is not None else None,
            score=float(r["score"]),
        )
        for r in rows
    ]

    return EventsResponse(
        items=events,
        total=total_count,
        page=page,
        page_size=page_size,
        total_pages=total_pages
    )
