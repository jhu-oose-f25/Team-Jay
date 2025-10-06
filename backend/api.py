from datetime import datetime
from typing import Optional, List, Dict, Any
from fastapi import FastAPI, Query, HTTPException, Header
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import text
from db import run_sql
from fastapi.middleware.cors import CORSMiddleware
from uuid import UUID, uuid4
import json

# Database URL
DATABASE_URL = 'postgresql://postgres.aqaptkkmbmxrecosltfw:team-jay12345%21@aws-1-us-east-2.pooler.supabase.com:5432/postgres?sslmode=require'

# Create engine
engine = create_engine(DATABASE_URL, connect_args={"sslmode": "require"})

app = FastAPI(
    title="Baltimore Events API",
    description="API for event discovery and user preference management",
    version="2.0.0"
)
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

# === Profiles & Interests Models ===

class ProfileCreate(BaseModel):
    """Request body for creating a new profile"""
    user_id: Optional[UUID] = Field(None, description="Optional user ID to associate with profile")
    username: Optional[str] = Field(None, max_length=50)
    email: Optional[str] = Field(None, max_length=100)
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "username": "john_doe",
                    "email": "john@example.com"
                }
            ]
        }
    }

class ProfileResponse(BaseModel):
    """Response for profile creation"""
    id: UUID
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "id": "123e4567-e89b-12d3-a456-426614174000"
                }
            ]
        }
    }

class InterestOut(BaseModel):
    """Interest catalog item"""
    id: UUID
    slug: str
    name: str
    description: Optional[str] = None
    icon: Optional[str] = None
    color: Optional[str] = None
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "id": "123e4567-e89b-12d3-a456-426614174001",
                    "slug": "music",
                    "name": "Music",
                    "description": "Live music, concerts, and performances",
                    "icon": "music",
                    "color": "#FF6B6B"
                }
            ]
        }
    }

class InterestPreferenceItem(BaseModel):
    """Single interest preference item for PUT request"""
    slug: Optional[str] = Field(None, description="Interest slug (e.g., 'music', 'tech')")
    id: Optional[UUID] = Field(None, description="Interest ID (alternative to slug)")
    weight: float = Field(..., ge=0.0, le=1.0, description="Preference weight between 0 and 1")
    
    @field_validator('weight')
    @classmethod
    def clamp_weight(cls, v):
        """Ensure weight is clamped between 0 and 1"""
        return max(0.0, min(1.0, v))
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "slug": "music",
                    "weight": 0.8
                }
            ]
        }
    }

class InterestPreferencesUpdate(BaseModel):
    """Request body for updating user interest preferences"""
    items: List[InterestPreferenceItem] = Field(..., description="List of interest preferences")
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "items": [
                        {"slug": "music", "weight": 0.9},
                        {"slug": "tech", "weight": 0.7},
                        {"slug": "arts", "weight": 0.5}
                    ]
                }
            ]
        }
    }

class UserInterestOut(BaseModel):
    """User's interest preference with full details"""
    slug: str
    name: str
    weight: float
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "slug": "music",
                    "name": "Music",
                    "weight": 0.9
                }
            ]
        }
    }

class UserInterestsResponse(BaseModel):
    """Response containing user's interest preferences"""
    interests: List[UserInterestOut]
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "interests": [
                        {"slug": "music", "name": "Music", "weight": 0.9},
                        {"slug": "tech", "name": "Tech", "weight": 0.7}
                    ]
                }
            ]
        }
    }

@app.get("/healthz")
def health_check():
    return {"ok": True}

@app.get("/events", response_model=EventsResponse)
def list_events(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    rank_by: str = Query("score", description="Ranking method: 'score', 'date_asc', 'date_desc', 'distance', 'title_asc', 'title_desc'"),
    lat: float = Query(39.3302, description="User latitude for distance calculation"),
    lon: float = Query(-76.6219, description="User longitude for distance calculation")
):
    try:
        with engine.connect() as conn:
            # Get current time for filtering
            current_time = datetime.now()

            # Get total count of future events only
            count_result = conn.execute(text("""
                SELECT count(*) FROM app.events e
                WHERE e.start_at > :current_time
            """), {"current_time": current_time})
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

            # Get events - only future events with distance calculation
            sql_query = f"""
            SELECT e.id, e.title, e.start_at, e.end_at, e.url,
                   c.name as category, e.venue_name, e.city, e.state,
                   CASE
                       WHEN e.city = 'Baltimore' THEN 0.5
                       WHEN e.city ILIKE '%towson%' THEN 5.2
                       WHEN e.city ILIKE '%columbia%' THEN 12.1
                       WHEN e.city ILIKE '%annapolis%' THEN 25.8
                       WHEN e.city ILIKE '%washington%' THEN 35.2
                       WHEN e.venue_name ILIKE '%inner harbor%' THEN 0.3
                       WHEN e.venue_name ILIKE '%fells point%' THEN 1.2
                       WHEN e.venue_name ILIKE '%canton%' THEN 1.8
                       ELSE 5.0
                   END as distance_mi
            FROM app.events e
            LEFT JOIN app.categories c ON c.id = e.category_id
            WHERE e.start_at > :current_time
            {order_clause}
            LIMIT :limit OFFSET :offset
            """

            params = {
                "limit": page_size,
                "offset": (page - 1) * page_size,
                "current_time": current_time,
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
                category=row[5] or "Other",
                venue_name=row[6] or "TBD",
                city=row[7] or "Baltimore",
                state=row[8] or "MD",
                distance_mi=float(row[9]) if row[9] is not None else None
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
        for r in rows
    ]


# ========================================
# PROFILES & INTERESTS API (Person B)
# ========================================

def _validate_profile_id_header(x_profile_id: Optional[str]) -> Optional[UUID]:
    """Helper to validate X-Profile-Id header"""
    if x_profile_id is None:
        return None
    try:
        return UUID(x_profile_id)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid UUID format in X-Profile-Id header: {x_profile_id}")


@app.post("/profiles", response_model=ProfileResponse, status_code=201, tags=["Profiles"])
def create_profile(
    profile_data: ProfileCreate,
    x_profile_id: Optional[str] = Header(None, description="Optional profile ID to use (must be valid UUID)")
):
    """
    [B1] Create a new user profile and initialize bandit state.
    
    - Creates a new profile row with optional user_id, username, email
    - Initializes bandit_state with identity matrix (λI) and zero bias vector
    - Returns the generated profile ID
    
    **Example:**
    ```json
    POST /profiles
    {
        "username": "alice",
        "email": "alice@example.com"
    }
    ```
    
    **Response:**
    ```json
    {
        "id": "123e4567-e89b-12d3-a456-426614174000"
    }
    ```
    """
    # Validate X-Profile-Id if provided (for consistency)
    _validate_profile_id_header(x_profile_id)
    
    # Generate new profile ID
    profile_id = uuid4()
    
    # Determine user_id - use provided or generate new one
    user_id = profile_data.user_id if profile_data.user_id else uuid4()
    
    # Ensure email has a value (generate placeholder if not provided)
    email = profile_data.email if profile_data.email else f"user_{profile_id}@placeholder.com"
    
    try:
        # Insert profile
        run_sql(
            text("""
                INSERT INTO app.profiles (id, user_id, username, email, created_at, updated_at)
                VALUES (:id, :user_id, :username, :email, now(), now())
            """),
            {
                "id": profile_id,
                "user_id": user_id,
                "username": profile_data.username,
                "email": email
            }
        )
        
        # Get number of interests for dimension
        dim_result = run_sql(text("SELECT COUNT(*) as cnt FROM app.interests")).fetchone()
        dim = dim_result[0] if dim_result else 10
        
        # Initialize bandit_state with λI (identity matrix scaled by lambda=1.0) and zero bias
        # A = [[1,0,0,...], [0,1,0,...], ...] (identity)
        # b = [0, 0, 0, ...]
        identity_matrix = [[1.0 if i == j else 0.0 for j in range(dim)] for i in range(dim)]
        zero_vector = [0.0] * dim
        
        run_sql(
            text("""
                INSERT INTO app.bandit_state (profile_id, dim, a, b, updated_at)
                VALUES (:profile_id, :dim, :a, :b, now())
            """),
            {
                "profile_id": profile_id,
                "dim": dim,
                "a": json.dumps(identity_matrix),
                "b": json.dumps(zero_vector)
            }
        )
        
        return ProfileResponse(id=profile_id)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create profile: {str(e)}")


@app.get("/interests", response_model=List[InterestOut], tags=["Interests"])
def get_interests(
    x_profile_id: Optional[str] = Header(None, description="Optional profile ID (not used for this endpoint)")
):
    """
    [B2] Get the catalog of all available interests.
    
    Returns all interests sorted alphabetically by name.
    
    **Example Response:**
    ```json
    [
        {
            "id": "123e4567-e89b-12d3-a456-426614174001",
            "slug": "arts",
            "name": "Arts",
            "description": "Visual arts, galleries, and exhibitions",
            "icon": "palette",
            "color": "#9B59B6"
        },
        {
            "id": "123e4567-e89b-12d3-a456-426614174002",
            "slug": "music",
            "name": "Music",
            "description": "Live music, concerts, and performances",
            "icon": "music",
            "color": "#FF6B6B"
        }
    ]
    ```
    """
    # Validate X-Profile-Id if provided (B5 requirement)
    _validate_profile_id_header(x_profile_id)
    
    rows = run_sql(
        text("""
            SELECT id, slug, name, description, icon, color
            FROM app.interests
            ORDER BY name
        """)
    ).mappings().all()
    
    return [
        InterestOut(
            id=r["id"],
            slug=r["slug"] or "",  # Handle NULL slugs
            name=r["name"],
            description=r["description"],
            icon=r["icon"],
            color=r["color"]
        )
        for r in rows
    ]


@app.put("/profiles/{profile_id}/interests", status_code=200, tags=["Profiles", "Interests"])
def update_profile_interests(
    profile_id: UUID,
    preferences: InterestPreferencesUpdate,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID")
):
    """
    [B3] Set user's interest preferences.
    
    - Accepts list of interests with weights (0.0 to 1.0)
    - Can identify interests by slug or ID
    - Automatically clamps weights to [0, 1] range
    - Upserts preferences (updates if exists, inserts if new)
    - Returns 404 if profile doesn't exist
    - Returns 422 if interest slug/id is invalid
    
    **Example Request:**
    ```json
    PUT /profiles/{profile_id}/interests
    {
        "items": [
            {"slug": "music", "weight": 0.9},
            {"slug": "tech", "weight": 0.7},
            {"slug": "arts", "weight": 0.5}
        ]
    }
    ```
    
    You can also use X-Profile-Id header instead of path parameter.
    """
    # [B5] Support X-Profile-Id header as alternative
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    # Verify profile exists (404 if not)
    profile_check = run_sql(
        text("SELECT id FROM app.profiles WHERE id = :profile_id"),
        {"profile_id": effective_profile_id}
    ).fetchone()
    
    if not profile_check:
        raise HTTPException(status_code=404, detail=f"Profile {effective_profile_id} not found")
    
    # Process each interest preference
    for item in preferences.items:
        # Find interest by slug or id
        if item.slug:
            interest_row = run_sql(
                text("SELECT id FROM app.interests WHERE slug = :slug"),
                {"slug": item.slug}
            ).fetchone()
        elif item.id:
            interest_row = run_sql(
                text("SELECT id FROM app.interests WHERE id = :id"),
                {"id": item.id}
            ).fetchone()
        else:
            raise HTTPException(status_code=422, detail="Must provide either slug or id for interest")
        
        if not interest_row:
            identifier = item.slug if item.slug else str(item.id)
            raise HTTPException(status_code=422, detail=f"Interest '{identifier}' not found")
        
        interest_id = interest_row[0]
        
        # Upsert user_interest (PostgreSQL specific)
        run_sql(
            text("""
                INSERT INTO app.user_interests (id, profile_id, interest_id, weight, created_at)
                VALUES (gen_random_uuid(), :profile_id, :interest_id, :weight, now())
                ON CONFLICT (profile_id, interest_id) 
                DO UPDATE SET weight = :weight
            """),
            {
                "profile_id": effective_profile_id,
                "interest_id": interest_id,
                "weight": item.weight
            }
        )
    
    return {"message": "Interests updated successfully", "profile_id": str(effective_profile_id)}


@app.get("/profiles/{profile_id}/interests", response_model=UserInterestsResponse, tags=["Profiles", "Interests"])
def get_profile_interests(
    profile_id: UUID,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID")
):
    """
    [B4] Get user's interest preferences.
    
    Returns the saved preferences with slug, name, and weight for each interest.
    Returns empty list if user has no preferences set.
    
    **Example Response:**
    ```json
    {
        "interests": [
            {"slug": "music", "name": "Music", "weight": 0.9},
            {"slug": "tech", "name": "Tech", "weight": 0.7},
            {"slug": "arts", "name": "Arts", "weight": 0.5}
        ]
    }
    ```
    
    You can also use X-Profile-Id header instead of path parameter.
    """
    # [B5] Support X-Profile-Id header as alternative
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    # Get user's interests with details
    rows = run_sql(
        text("""
            SELECT i.slug, i.name, ui.weight
            FROM app.user_interests ui
            JOIN app.interests i ON i.id = ui.interest_id
            WHERE ui.profile_id = :profile_id
            ORDER BY ui.weight DESC, i.name
        """),
        {"profile_id": effective_profile_id}
    ).mappings().all()
    
    interests = [
        UserInterestOut(
            slug=r["slug"] or "",
            name=r["name"],
            weight=float(r["weight"])
        )
        for r in rows
    ]
    
    return UserInterestsResponse(interests=interests)


# Run with uvicorn if executed directly
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
