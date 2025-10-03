from datetime import datetime
from typing import Optional, List
from fastapi import FastAPI, Query
from pydantic import BaseModel
from sqlalchemy import create_engine, text
from fastapi.middleware.cors import CORSMiddleware
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
repo_root = Path(__file__).resolve().parents[1]
backend_dir = Path(__file__).resolve().parent
load_dotenv(repo_root / ".env")
load_dotenv(backend_dir / ".env")

DATABASE_URL = os.environ["DATABASE_URL"].strip()

# Simple database engine
engine = create_engine(DATABASE_URL, connect_args={"sslmode": "require"})

app = FastAPI(title="Baltimore Events API")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Default coordinates (JHU)
DEFAULT_LAT = 39.3302
DEFAULT_LON = -76.6219

class EventOut(BaseModel):
    id: str
    title: str
    start_at: datetime
    end_at: datetime
    url: str
    category: str
    venue_name: str
    city: str
    state: str
    distance_mi: Optional[float] = None

class EventsResponse(BaseModel):
    items: List[EventOut]
    total: int
    page: int
    page_size: int
    total_pages: int

@app.get("/healthz")
def health_check():
    return {"ok": True}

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
    # Prepare parameters
    params = {
        "start_at": date_start.isoformat() if date_start else None,
        "end_at": date_end.isoformat() if date_end else None,
        "category": category,
        "lat": lat,
        "lon": lon,
        "max_distance": distance_mi,
        "limit": page_size,
        "offset": (page - 1) * page_size
    }

    try:
        # Get total count
        count_sql = """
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
            end as distance_mi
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

        with engine.connect() as conn:
            count_result = conn.execute(text(count_sql), params)
            total_count = count_result.fetchone()[0]

            # Get events
            sql_query = get_sql_query(rank_by)
            result = conn.execute(text(sql_query), params)
            rows = result.fetchall()

        # Calculate total pages
        total_pages = (total_count + page_size - 1) // page_size

        events = [
            EventOut(
                id=str(row[0]),
                title=row[1],
                start_at=row[2],
                end_at=row[3],
                url=row[4],
                category=row[5],
                venue_name=row[6],
                city=row[7],
                state=row[8],
                distance_mi=row[9]
            )
            for row in rows
        ]

        return EventsResponse(
            items=events,
            total=total_count,
            page=page,
            page_size=page_size,
            total_pages=total_pages
        )

    except Exception as e:
        print(f"Database error: {e}")
        raise
