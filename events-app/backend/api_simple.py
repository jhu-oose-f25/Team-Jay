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
    rank_by: str = Query("score", description="Ranking method: 'score', 'date_asc', 'date_desc', 'distance', 'title_asc', 'title_desc'")
):
    try:
        with engine.connect() as conn:
            # Get total count
            count_result = conn.execute(text("SELECT count(*) FROM app.events"))
            total_count = count_result.fetchone()[0]

            # Simple query based on ranking
            if rank_by == "date_asc":
                order_clause = "ORDER BY e.start_at ASC"
            elif rank_by == "date_desc":
                order_clause = "ORDER BY e.start_at DESC"
            elif rank_by == "title_asc":
                order_clause = "ORDER BY e.title ASC"
            elif rank_by == "title_desc":
                order_clause = "ORDER BY e.title DESC"
            else:  # default to score or date
                order_clause = "ORDER BY e.start_at ASC"

            # Get events
            sql_query = f"""
            SELECT e.id, e.title, e.start_at, e.end_at, e.url,
                   c.name as category, e.venue_name, e.city, e.state
            FROM app.events e
            LEFT JOIN app.categories c ON c.id = e.category_id
            {order_clause}
            LIMIT :limit OFFSET :offset
            """

            params = {
                "limit": page_size,
                "offset": (page - 1) * page_size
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
                category=row[5] or "Other",
                venue_name=row[6] or "TBD",
                city=row[7] or "Baltimore",
                state=row[8] or "MD",
                distance_mi=None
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
