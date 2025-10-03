from datetime import datetime
from typing import Optional, List
from fastapi import FastAPI, Query
from pydantic import BaseModel
from sqlalchemy import create_engine, text
from fastapi.middleware.cors import CORSMiddleware

# Database URL
DATABASE_URL = 'postgresql://postgres.aqaptkkmbmxrecosltfw:team-jay12345%21@aws-1-us-east-2.pooler.supabase.com:5432/postgres?sslmode=require'

# Create engine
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

@app.get("/events", response_model=EventsResponse)
def list_events(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    rank_by: str = Query("score", description="Ranking method: 'score', 'date_asc', 'date_desc', 'distance', 'title_asc', 'title_desc'"),
    lat: float = Query(39.290385, description="Latitude for distance calculation"),
    lon: float = Query(-76.612190, description="Longitude for distance calculation")
):
    try:
        with engine.connect() as conn:
            # Get total count (only future events)
            count_result = conn.execute(text("SELECT count(*) FROM app.events WHERE start_at >= NOW()"))
            total_count = count_result.fetchone()[0]

            # Build ORDER BY clause based on ranking
            if rank_by == "date_asc":
                order_clause = "ORDER BY e.start_at ASC"
            elif rank_by == "date_desc":
                order_clause = "ORDER BY e.start_at DESC"
            elif rank_by == "title_asc":
                order_clause = "ORDER BY e.title ASC"
            elif rank_by == "title_desc":
                order_clause = "ORDER BY e.title DESC"
            elif rank_by == "distance":
                # For distance, order by calculated distance
                order_clause = "ORDER BY distance_mi ASC NULLS LAST"
            else:  # default to score (date ascending)
                order_clause = "ORDER BY e.start_at ASC"

            # Get events with proper handling of NULL values and distance calculation
            sql_query = f"""
            SELECT e.id, e.title, e.start_at, e.end_at, e.url,
                   COALESCE(c.name, 'Other') as category,
                   COALESCE(e.venue_name, 'TBD') as venue_name,
                   COALESCE(e.city, 'Baltimore') as city,
                   COALESCE(e.state, 'MD') as state,
                   CASE
                     WHEN e.lat IS NOT NULL AND e.lon IS NOT NULL THEN
                       2 * 3958.7613 * ASIN(SQRT(
                         POW(SIN(RADIANS((:lat - e.lat) / 2)),2) +
                         COS(RADIANS(e.lat)) * COS(RADIANS(:lat)) *
                         POW(SIN(RADIANS((:lon - e.lon) / 2)),2)
                       ))
                     ELSE NULL
                   END AS distance_mi
            FROM app.events e
            LEFT JOIN app.categories c ON c.id = e.category_id
            WHERE e.start_at >= NOW()
            {order_clause}
            LIMIT :limit OFFSET :offset
            """

            params = {
                "limit": page_size,
                "offset": (page - 1) * page_size,
                "lat": lat,
                "lon": lon
            }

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
                distance_mi=row[9] if row[9] is not None else None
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
