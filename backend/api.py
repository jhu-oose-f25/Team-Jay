from collections import defaultdict
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any, Literal, Mapping
from fastapi import FastAPI, Query, HTTPException, Header, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field, field_validator, EmailStr
from sqlalchemy import text, bindparam
from fastapi.middleware.cors import CORSMiddleware
from uuid import UUID, uuid4
from dataclasses import dataclass
import json
import logging
import time
import os
import httpx
import traceback

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    # Load .env file from backend directory or parent directory
    env_path = os.path.join(os.path.dirname(__file__), '.env')
    if not os.path.exists(env_path):
        # Try parent directory
        env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
    if os.path.exists(env_path):
        load_dotenv(env_path)
except ImportError:
    # python-dotenv not installed, try to load from environment directly
    pass

# Configure logging
logger = logging.getLogger(__name__)

# Use try/except to support both import styles (for compatibility)
try:
    from backend.db import run_sql, run_sql_first, run_sql_all, engine, sync_event_geom
    from backend.bandit import (
        INTEREST_ORDER, load_profile_vector, load_event_interest_matrix,
        ensure_bandit_state, load_linucb_state,
        build_features_v2, classic_score, linucb_score, build_explanations,
        fetch_feedback_interest_map, feedback_score_for_event, process_feedback_learning,
        build_explanations_rich, fetch_feedback_grouptype_map, feature_dim
    )

    from backend.dedupe import get_event_aliases, get_canonical_event
    from backend.integrity_checks import run_all_checks
except ModuleNotFoundError:
    from db import run_sql, run_sql_first, run_sql_all, engine, sync_event_geom
    from bandit import (
        INTEREST_ORDER, build_features_v2,          
        classic_score, linucb_score,
        fetch_feedback_interest_map, feedback_score_for_event, process_feedback_learning,
        build_explanations_rich,    
        feature_dim, load_profile_vector, load_event_interest_matrix,
        ensure_bandit_state, load_linucb_state, build_explanations,
        fetch_feedback_grouptype_map,
    )
    from dedupe import get_event_aliases, get_canonical_event
    from integrity_checks import run_all_checks


app = FastAPI(
    title="Baltimore Events API",
    description="API for event discovery and user preference management",
    version="2.0.0",
)

# CORS Configuration - use environment variable for security
# In production, set CORS_ORIGINS to specific domains (e.g., "https://yourdomain.com")
# For development, defaults to wildcard (allows all origins)
ALLOWED_ORIGINS = os.getenv("CORS_ORIGINS", "*")
if ALLOWED_ORIGINS == "*":
    allowed_origins_list = ["*"]
else:
    allowed_origins_list = [origin.strip() for origin in ALLOWED_ORIGINS.split(",")]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ========================================
# GLOBAL EXCEPTION HANDLERS
# ========================================

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Global exception handler to ensure CORS headers are always included,
    even when unhandled exceptions occur.
    Note: HTTPException and RequestValidationError are handled by specific handlers.
    """
    # Don't handle HTTPException here - it has its own handler
    if isinstance(exc, HTTPException):
        raise exc
    
    logger.error(f"Unhandled exception: {str(exc)}\n{traceback.format_exc()}")
    
    # Create JSON response with error details
    response = JSONResponse(
        status_code=500,
        content={
            "detail": f"Internal server error: {str(exc)}" if str(exc) else "Internal server error"
        }
    )
    
    # Add CORS headers manually to ensure they're present
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Credentials"] = "true"
    response.headers["Access-Control-Allow-Methods"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "*"
    
    return response


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """
    Handler for HTTPException to ensure CORS headers are included.
    """
    response = JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )
    
    # Add CORS headers manually
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Credentials"] = "true"
    response.headers["Access-Control-Allow-Methods"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "*"
    
    return response


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Handler for validation errors to ensure CORS headers are included.
    """
    response = JSONResponse(
        status_code=422,
        content={"detail": exc.errors()}
    )
    
    # Add CORS headers manually
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Credentials"] = "true"
    response.headers["Access-Control-Allow-Methods"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "*"
    
    return response


# ========================================
# C5: PERFORMANCE MONITORING MIDDLEWARE
# ========================================

@app.middleware("http")
async def timing_middleware(request: Request, call_next):
    """
    [C5] Performance monitoring middleware.
    
    Logs request timing for all /events and /admin endpoints.
    Helps track p50/p95 latencies for performance validation.
    """
    start_time = time.time()
    response = await call_next(request)
    duration_ms = (time.time() - start_time) * 1000
    
    # Log performance for key endpoints
    if request.url.path.startswith(("/events", "/admin")):
        log_data = {
            "path": request.url.path,
            "method": request.method,
            "status": response.status_code,
            "duration_ms": round(duration_ms, 2),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        logger.info(f"PERF: {json.dumps(log_data)}")
    
    # Add performance header to response
    response.headers["X-Response-Time-Ms"] = str(round(duration_ms, 2))
    
    return response

def _as_aware_utc(dt: datetime) -> datetime:
    """Return a timezone-aware UTC datetime for safe arithmetic."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class EventOut(BaseModel):
    # Keep id as string to avoid UUID/int validation issues
    id: str
    title: str
    description: Optional[str] = None
    start_at: datetime
    end_at: Optional[datetime] = None
    url: Optional[str] = None
    category: Optional[str] = None
    venue_name: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    provider: Optional[str] = None
    organizer_name: Optional[str] = None
    distance_mi: Optional[float] = None
    score: float = 0.0
    explanations: Optional[List[str]] = None
    # Additional fields for address/map features
    street: Optional[str] = None
    postal_code: Optional[str] = None
    formatted_address: Optional[str] = None
    lat: Optional[float] = None
    lon: Optional[float] = None
    friends_attending: int = 0
    friends_interested: int = 0
    friends_attended: int = 0
    friends_bookmarked: int = 0
    friend_activity: Optional[List["FriendActivityItem"]] = None
    friend_recommendation_reason: Optional[str] = None


class FriendActivityItem(BaseModel):
    """Details about a friend engaging with an event."""
    profile_id: str
    display_name: Optional[str] = None
    username: Optional[str] = None
    status: Literal["bookmarked", "interested", "attending", "attended"]


FRIEND_STATUS_PRIORITY = {
    "bookmarked": 1,
    "interested": 2,
    "attending": 3,
    "attended": 4,
}


def _format_friend_name(row: Mapping[str, Any]) -> str:
    """Prefer first/last name, fall back to username."""
    first = row.get("first_name")
    last = row.get("last_name")
    username = row.get("username")
    name_parts = [part for part in [first, last] if part]
    if name_parts:
        return " ".join(name_parts)
    return username or "Friend"


def _record_friend_activity(entry: Dict[str, Any], row: Mapping[str, Any], status: str) -> None:
    """Upsert friend activity entry, keeping the highest-priority status."""
    profile_id = str(row["profile_id"])
    activities: Dict[str, Dict[str, Any]] = entry.setdefault("activities", {})
    current = activities.get(profile_id)
    payload = {
        "profile_id": profile_id,
        "display_name": _format_friend_name(row),
        "username": row.get("username"),
        "status": status,
    }
    if not current or FRIEND_STATUS_PRIORITY[status] > FRIEND_STATUS_PRIORITY.get(current["status"], 0):
        activities[profile_id] = payload


def _friend_reason(entry: Dict[str, Any]) -> Optional[str]:
    """Build a short sentence explaining the friend-based recommendation."""
    attending = entry.get("friends_attending", 0)
    interested = entry.get("friends_interested", 0)
    bookmarked = entry.get("friends_bookmarked", 0)
    attended = entry.get("friends_attended", 0)

    def _pluralize(count: int, label: str) -> str:
        return f"{count} {label}" if count == 1 else f"{count} {label}s"

    if attending:
        return f"{_pluralize(attending, 'friend')} planning to go"
    if interested:
        return f"{_pluralize(interested, 'friend')} interested in this"
    if bookmarked:
        return f"{_pluralize(bookmarked, 'friend')} saved this event"
    if attended:
        return f"{_pluralize(attended, 'friend')} attended before"
    return None


def _fetch_friend_event_activity(
    profile_id: UUID,
    event_ids: List[str],
    conn: Optional[Any] = None,
) -> Dict[str, Dict[str, Any]]:
    """Return friend engagement stats for the provided event IDs."""
    if not profile_id or not event_ids:
        return {}

    unique_event_ids = sorted({str(eid) for eid in event_ids if eid})
    if not unique_event_ids:
        return {}

    def _collect(connection) -> Dict[str, Dict[str, Any]]:
        friend_rows = connection.execute(
            text("""
                set search_path=app,public;
                SELECT following_id::text AS friend_id
                FROM follows
                WHERE follower_id = :pid AND status = 'approved'
            """),
            {"pid": profile_id},
        ).fetchall()

        friend_ids = [row[0] for row in friend_rows if row and row[0]]
        if not friend_ids:
            return {}

        attendance_sql = text("""
            set search_path=app,public;
            SELECT a.event_id::text AS event_id,
                   a.profile_id::text AS profile_id,
                   a.status,
                   p.username,
                   p.first_name,
                   p.last_name
            FROM attendance a
            JOIN profiles p ON p.id = a.profile_id
            WHERE a.profile_id::text IN :friend_ids
              AND a.event_id::text IN :event_ids
        """).bindparams(
            bindparam("friend_ids", value=friend_ids, expanding=True),
            bindparam("event_ids", value=unique_event_ids, expanding=True),
        )

        bookmark_sql = text("""
            set search_path=app,public;
            SELECT b.event_id::text AS event_id,
                   b.profile_id::text AS profile_id,
                   p.username,
                   p.first_name,
                   p.last_name
            FROM bookmarks b
            JOIN profiles p ON p.id = b.profile_id
            WHERE b.profile_id::text IN :friend_ids
              AND b.event_id::text IN :event_ids
        """).bindparams(
            bindparam("friend_ids", value=friend_ids, expanding=True),
            bindparam("event_ids", value=unique_event_ids, expanding=True),
        )

        # Fetch and convert to dicts immediately while connection is open
        attendance_result = connection.execute(attendance_sql)
        attendance_all = attendance_result.fetchall()
        attendance_rows = [dict(row._mapping) for row in attendance_all]
        
        bookmark_result = connection.execute(bookmark_sql)
        bookmark_all = bookmark_result.fetchall()
        bookmark_rows = [dict(row._mapping) for row in bookmark_all]
        
        return _process_friend_activity(attendance_rows, bookmark_rows)

    if conn is not None:
        return _collect(conn)

    with engine.begin() as connection:
        return _collect(connection)


def _process_friend_activity(attendance_rows, bookmark_rows):
    stats: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
        "friends_attending": 0,
        "friends_interested": 0,
        "friends_attended": 0,
        "friends_bookmarked": 0,
        "activities": {},
    })

    for row in attendance_rows:
        event_id = row["event_id"]
        status = row["status"] or "interested"
        entry = stats[event_id]
        if status == "attending":
            entry["friends_attending"] += 1
        elif status == "interested":
            entry["friends_interested"] += 1
        elif status == "attended":
            entry["friends_attended"] += 1
        _record_friend_activity(entry, row, status)

    for row in bookmark_rows:
        event_id = row["event_id"]
        entry = stats[event_id]
        entry["friends_bookmarked"] += 1
        _record_friend_activity(entry, row, "bookmarked")

    finalized: Dict[str, Dict[str, Any]] = {}
    for event_id, data in stats.items():
        activities = list(data["activities"].values())
        activities.sort(key=lambda act: (-FRIEND_STATUS_PRIORITY.get(act["status"], 0), act["display_name"]))
        data["activities"] = activities
        data["reason"] = _friend_reason(data)
        finalized[event_id] = data

    return finalized


def _friend_score_boost(entry: Dict[str, Any]) -> float:
    """Calculate a bounded boost to the score based on friend activity."""
    attending = entry.get("friends_attending", 0) + entry.get("friends_attended", 0)
    interested = entry.get("friends_interested", 0)
    bookmarked = entry.get("friends_bookmarked", 0)
    raw = attending * 0.12 + interested * 0.06 + bookmarked * 0.03
    return min(0.35, raw)


FRIENDS_FILTER_SQL = """
(
    EXISTS (
        SELECT 1
        FROM follows f_att
        JOIN attendance fa ON fa.profile_id = f_att.following_id
        WHERE f_att.follower_id = :profile_id
          AND f_att.status = 'approved'
          AND fa.event_id = e.id
    )
    OR EXISTS (
        SELECT 1
        FROM follows f_book
        JOIN bookmarks fb ON fb.profile_id = f_book.following_id
        WHERE f_book.follower_id = :profile_id
          AND f_book.status = 'approved'
          AND fb.event_id = e.id
    )
)
"""


@dataclass
class EventFilterContext:
    """Parsed and normalized filters for list_events queries."""
    now: datetime
    search_term: Optional[str]
    category_list: List[str]
    noise_level_list: List[str]
    group_type_list: List[str]
    date_start: Optional[datetime]
    date_end: Optional[datetime]


def _parse_event_filter_context(
    categories: Optional[str],
    noise_levels: Optional[str],
    group_types: Optional[str],
    q: Optional[str],
    date_start: Optional[str],
    date_end: Optional[str],
) -> EventFilterContext:
    now = datetime.now(timezone.utc)
    # Safely parse comma-separated lists
    try:
        category_list = [cat.strip() for cat in categories.split(",") if cat.strip()] if categories else []
    except (AttributeError, ValueError) as e:
        logger.warning(f"Error parsing categories '{categories}': {e}")
        category_list = []
    
    try:
        noise_level_list = [nl.strip().lower() for nl in noise_levels.split(",") if nl.strip()] if noise_levels else []
    except (AttributeError, ValueError) as e:
        logger.warning(f"Error parsing noise_levels '{noise_levels}': {e}")
        noise_level_list = []
    
    try:
        group_type_list = [gt.strip().lower() for gt in group_types.split(",") if gt.strip()] if group_types else []
    except (AttributeError, ValueError) as e:
        logger.warning(f"Error parsing group_types '{group_types}': {e}")
        group_type_list = []
    
    try:
        search_term = q.strip() if q and q.strip() else None
    except (AttributeError, ValueError) as e:
        logger.warning(f"Error parsing search query '{q}': {e}")
        search_term = None

    def _parse_date(value: Optional[str], label: str) -> Optional[datetime]:
        if not value:
            return None
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return _as_aware_utc(dt)
        except Exception as exc:
            logger.warning(f"Invalid {label} format: {value}, error: {exc}")
            return None

    return EventFilterContext(
        now=now,
        search_term=search_term,
        category_list=category_list,
        noise_level_list=noise_level_list,
        group_type_list=group_type_list,
        date_start=_parse_date(date_start, "date_start"),
        date_end=_parse_date(date_end, "date_end"),
    )


def _build_event_filter_conditions(
    filters: EventFilterContext,
    *,
    profile_id: Optional[UUID],
    bookmarked_only: bool,
    friends_only: bool,
) -> tuple[List[str], Dict[str, Any], str, bool]:
    conditions = ["e.start_at > :now"]
    params: Dict[str, Any] = {"now": filters.now}
    bookmark_join = ""

    if bookmarked_only:
        if not profile_id:
            raise HTTPException(status_code=400, detail="profile_id is required when bookmarked_only is True")
        bookmark_join = "INNER JOIN bookmarks b ON b.event_id = e.id"
        params["profile_id"] = profile_id

    if friends_only:
        if not profile_id:
            raise HTTPException(status_code=400, detail="profile_id is required when friends_only is True")
        params["profile_id"] = profile_id
        conditions.append(FRIENDS_FILTER_SQL)

    if filters.search_term:
        conditions.append(
            "(e.title ILIKE :search_term OR e.description ILIKE :search_term OR "
            "e.venue_name ILIKE :search_term OR e.organizer_name ILIKE :search_term OR "
            "e.city ILIKE :search_term)"
        )
        params["search_term"] = f"%{filters.search_term}%"

    if filters.date_start:
        conditions.append("e.end_at >= :date_start")
        params["date_start"] = filters.date_start
    if filters.date_end:
        conditions.append("e.start_at <= :date_end")
        params["date_end"] = filters.date_end

    needs_category_join = bool(filters.category_list)
    if filters.category_list:
        category_conditions = " OR ".join([f"c.name ILIKE :cat{i}" for i in range(len(filters.category_list))])
        conditions.append(f"({category_conditions})")
        for i, cat in enumerate(filters.category_list):
            params[f"cat{i}"] = f"%{cat}%"

    if filters.noise_level_list:
        noise_conditions = " OR ".join([f"e.noise_level = :noise{i}" for i in range(len(filters.noise_level_list))])
        conditions.append(f"({noise_conditions})")
        for i, nl in enumerate(filters.noise_level_list):
            params[f"noise{i}"] = nl

    if filters.group_type_list:
        group_conditions = " OR ".join([f"e.group_type = :group{i}" for i in range(len(filters.group_type_list))])
        conditions.append(f"({group_conditions})")
        for i, gt in enumerate(filters.group_type_list):
            params[f"group{i}"] = gt

    return conditions, params, bookmark_join, needs_category_join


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
    email: Optional[EmailStr] = Field(None, max_length=100, description="Valid email address")

    model_config = {
        "json_schema_extra": {
            "examples": [{"username": "john_doe", "email": "john@example.com"}]
        }
    }


class ProfileResponse(BaseModel):
    """Response for profile creation"""
    id: UUID

    model_config = {
        "json_schema_extra": {
            "examples": [{"id": "123e4567-e89b-12d3-a456-426614174000"}]
        }
    }


class OAuthTokenRequest(BaseModel):
    """Request body for OAuth authentication"""
    token: str = Field(..., description="OAuth access token or ID token from provider")
    provider: Literal["google", "facebook", "apple"] = Field(..., description="OAuth provider name")


class OAuthAuthResponse(BaseModel):
    """Response for OAuth authentication"""
    profile_id: UUID
    username: str
    email: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    avatar_url: Optional[str] = None
    is_new_user: bool = Field(..., description="Whether this is a newly created profile")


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
                    "color": "#FF6B6B",
                }
            ]
        }
    }


class InterestPreferenceItem(BaseModel):
    """Single interest preference item for PUT request"""
    slug: Optional[str] = Field(None, description="Interest slug (e.g., 'music', 'tech')")
    id: Optional[UUID] = Field(None, description="Interest ID (alternative to slug)")
    weight: float = Field(..., ge=0.0, le=1.0, description="Preference weight between 0 and 1")

    @field_validator("weight")
    @classmethod
    def clamp_weight(cls, v):
        """Ensure weight is clamped between 0 and 1"""
        return max(0.0, min(1.0, v))

    model_config = {
        "json_schema_extra": {"examples": [{"slug": "music", "weight": 0.8}]}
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
                        {"slug": "arts", "weight": 0.5},
                    ]
                }
            ]
        }
    }


class UserInterestOut(BaseModel):
    """User's interest preference with full details"""
    id: UUID
    slug: str
    name: str
    weight: float

    model_config = {
        "json_schema_extra": [
            {
                "examples": [
                    {
                        "id": "123e4567-e89b-12d3-a456-426614174001",
                        "slug": "music",
                        "name": "Music",
                        "weight": 0.9,
                    }
                ]
            }
        ]
    }


class UserInterestsResponse(BaseModel):
    """Response containing user's interest preferences"""
    interests: List[UserInterestOut]

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "interests": [
                        {
                            "id": "123e4567-e89b-12d3-a456-426614174001",
                            "slug": "music",
                            "name": "Music",
                            "weight": 0.9,
                        },
                        {
                            "id": "123e4567-e89b-12d3-a456-426614174002",
                            "slug": "tech",
                            "name": "Tech",
                            "weight": 0.7,
                        },
                    ]
                }
            ]
        }
    }


# === Follow/Following Models ===
class ProfileSummary(BaseModel):
    """Summary of a user profile for follow lists"""
    id: UUID
    username: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    avatar_url: Optional[str] = None
    bio: Optional[str] = None

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "id": "123e4567-e89b-12d3-a456-426614174000",
                    "username": "john_doe",
                    "first_name": "John",
                    "last_name": "Doe",
                    "avatar_url": "https://example.com/avatar.jpg",
                    "bio": "Event enthusiast"
                }
            ]
        }
    }


class FollowListResponse(BaseModel):
    """Response containing list of followers or following"""
    items: List[ProfileSummary]
    total: int

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "items": [
                        {
                            "id": "123e4567-e89b-12d3-a456-426614174000",
                            "username": "john_doe",
                            "first_name": "John",
                            "last_name": "Doe"
                        }
                    ],
                    "total": 1
                }
            ]
        }
    }


@app.get("/healthz")
def health_check():
    """Health check endpoint with database connectivity test."""
    try:
        import time
        start = time.time()
        result = run_sql(text("SELECT 1 as test"))
        duration_ms = (time.time() - start) * 1000
        return {
            "ok": True,
            "db": result.scalar_one(),
            "db_latency_ms": round(duration_ms, 2)
        }
    except Exception as e:
        return {
            "ok": False,
            "error": str(e)
        }


@app.get("/admin/ingest/runs")
def get_ingest_runs(
    source: Optional[str] = Query(None, description="Filter by source"),
    limit: int = Query(50, description="Number of runs to return"),
    status: Optional[str] = Query(None, description="Filter by status (running, completed, failed)")
):
    """Get ingestion job runs summary."""
    try:
        with engine.begin() as conn:
            # Build query
            query = "SELECT * FROM ingest_jobs WHERE 1=1"
            params = {}
            
            if source:
                query += " AND source = :source"
                params['source'] = source
            
            if status:
                query += " AND status = :status"
                params['status'] = status
            
            query += " ORDER BY start_time DESC LIMIT :limit"
            params['limit'] = limit
            
            result = conn.execute(text(query), params)
            runs = result.fetchall()
            
            # Convert to list of dictionaries
            runs_data = []
            for run in runs:
                runs_data.append({
                    'job_id': run.job_id,
                    'source': run.source,
                    'start_time': run.start_time.isoformat(),
                    'end_time': run.end_time.isoformat() if run.end_time else None,
                    'status': run.status,
                    'rows_inserted': run.rows_inserted,
                    'rows_updated': run.rows_updated,
                    'rows_failed': run.rows_failed,
                    'errors': run.errors,
                    'params': run.params,
                    'duration_seconds': (
                        (run.end_time - run.start_time).total_seconds() 
                        if run.end_time else None
                    )
                })
            
            return {
                'runs': runs_data,
                'total': len(runs_data),
                'filters': {
                    'source': source,
                    'status': status,
                    'limit': limit
                }
            }
            
    except Exception as e:
        logger.error(f"Error fetching ingest runs: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch ingest runs")


@app.get("/admin/ingest/status", tags=["Admin", "Ingest"])
def get_ingest_status():
    """
    [C4] Get aggregated ingestion statistics per source.
    
    Returns summary metrics including:
    - Success and error run counts
    - Total items inserted/updated/failed
    - Last run timestamp
    
    Optimized to complete in < 200ms.
    """
    try:
        start_time_perf = datetime.now(timezone.utc)
        
        with engine.begin() as conn:
            sql = text("""
                set search_path=app,public;
                SELECT 
                    source,
                    COUNT(*) FILTER (WHERE status = 'completed') AS success_runs,
                    COUNT(*) FILTER (WHERE status = 'failed') AS error_runs,
                    COUNT(*) FILTER (WHERE status = 'running') AS running_runs,
                    MAX(end_time) AS last_run,
                    COALESCE(SUM(rows_inserted), 0) AS total_inserted,
                    COALESCE(SUM(rows_updated), 0) AS total_updated,
                    COALESCE(SUM(rows_failed), 0) AS total_failed
                FROM ingest_jobs
                GROUP BY source
                ORDER BY source
            """)
            
            result = conn.execute(sql)
            rows = result.fetchall()
            
            items = [
                {
                    "source": row.source,
                    "success_runs": row.success_runs or 0,
                    "error_runs": row.error_runs or 0,
                    "running_runs": row.running_runs or 0,
                    "last_run": row.last_run.isoformat() if row.last_run else None,
                    "total_inserted": row.total_inserted or 0,
                    "total_updated": row.total_updated or 0,
                    "total_failed": row.total_failed or 0,
                }
                for row in rows
            ]
            
            duration_ms = (datetime.now(timezone.utc) - start_time_perf).total_seconds() * 1000
            
            logger.info(f"Ingest status query completed in {duration_ms:.2f}ms")
            
            return {
                "items": items,
                "count": len(items),
                "latency_ms": round(duration_ms, 2),
            }
            
    except Exception as e:
        logger.error(f"Error fetching ingest status: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch ingest status: {str(e)}")


@app.get("/events-mock", response_model=EventsResponse)
def list_events_mock(
    page: int = Query(1, ge=1),
    page_size: int = Query(12, ge=1, le=50),
) -> EventsResponse:
    """Mock events endpoint for when database is unavailable."""
    from datetime import datetime, timedelta
    
    # Generate mock events
    mock_events = []
    for i in range(min(page_size, 10)):
        start_date = datetime.now() + timedelta(days=i+1)
        mock_events.append({
            "id": f"mock-{i}",
            "title": f"Baltimore Event {i+1}: Tech Meetup",
            "description": "This is a sample event for testing purposes when the database is unavailable.",
            "start_at": start_date.isoformat() + "Z",
            "end_at": (start_date + timedelta(hours=2)).isoformat() + "Z",
            "url": f"https://example.com/event-{i}",
            "venue_name": f"Baltimore Venue {i+1}",
            "address_line1": "123 Main St",
            "city": "Baltimore",
            "state": "MD",
            "lat": 39.2904 + (i * 0.01),
            "lon": -76.6122 + (i * 0.01),
            "category": ["Technology", "Arts & Theatre", "Sports", "Music", "Food"][i % 5],
            "provider": "mock",
            "organizer_name": f"Mock Organizer {i+1}",
            "price": None if i % 2 == 0 else f"${10 + i * 5}",
            "created_at": datetime.now().isoformat() + "Z",
            "updated_at": datetime.now().isoformat() + "Z"
        })
    
    return EventsResponse(
        items=mock_events,
        total=50,  # Mock total
        page=page,
        page_size=page_size,
        total_pages=(50 + page_size - 1) // page_size
    )

@app.get("/events", response_model=EventsResponse)
def list_events(
    page: int = Query(1, ge=1),
    page_size: int = Query(12, ge=1, le=50),
    rank_by: str = Query(
        "score",
        description="Ranking: 'score', 'date_asc', 'date_desc', 'distance', 'title_asc', 'title_desc'",
    ),
    lat: float = Query(39.3299013, description="User latitude (default: Johns Hopkins University)"),
    lon: float = Query(-76.6230926, description="User longitude (default: Johns Hopkins University)"),
    profile_id: Optional[UUID] = Query(None, description="Profile for personalization"),
    strategy: Optional[Literal["bandit", "classic"]] = Query(
        None, description="Ranking strategy (defaults to bandit if profile_id provided)"
    ),
    explain: bool = Query(False, description="Include explanation strings"),
    categories: Optional[str] = Query(None, description="Filter by categories (comma-separated, e.g., 'Music,Arts,Tech')"),
    noise_levels: Optional[str] = Query(None, description="Filter by noise levels (comma-separated, e.g., 'quiet,medium')"),
    group_types: Optional[str] = Query(None, description="Filter by group types (comma-separated, e.g., 'big_group,family')"),
    date_start: Optional[str] = Query(None, description="Start of date range (ISO timestamp)"),
    date_end: Optional[str] = Query(None, description="End of date range (ISO timestamp)"),
    q: Optional[str] = Query(None, description="Full-text search across title, description, venue, organizer, and city"),
    bookmarked_only: bool = Query(False, description="Show only bookmarked events (requires profile_id)"),
    friends_only: bool = Query(False, description="Show only events with friend activity (requires profile_id)"),
):
    """
    - If rank_by != 'score': DB-ordered page (no re-ranking).
    - If rank_by == 'score': pull a candidate pool, compute scores in-memory (classic or bandit), then paginate.
    """
    if friends_only and not profile_id:
        raise HTTPException(status_code=400, detail="profile_id is required when friends_only is True")

    filters_ctx = _parse_event_filter_context(
        categories=categories,
        noise_levels=noise_levels,
        group_types=group_types,
        q=q,
        date_start=date_start,
        date_end=date_end,
    )
    conditions, base_params, bookmark_join, needs_category_join = _build_event_filter_conditions(
        filters_ctx,
        profile_id=profile_id,
        bookmarked_only=bookmarked_only,
        friends_only=friends_only,
    )
    where_sql = " AND ".join(conditions)

    logger.info(f"Fetching real events from database - page {page}, size {page_size}")

    with engine.connect() as conn:
        category_join = "LEFT JOIN categories c ON c.id = e.category_id" if needs_category_join else ""
        count_joins = " ".join(part for part in [bookmark_join, category_join] if part)
        count_sql = f"""
            set search_path=app,public; 
            SELECT COUNT(*) 
            FROM events e
            {count_joins}
            WHERE {where_sql}
        """

        total_count = conn.execute(text(count_sql), base_params).scalar_one()

        # -------------------------------
        # Non-score ordering (DB handles it)
        # -------------------------------
        if rank_by != "score":
            if rank_by == "date_asc":
                order_clause = "ORDER BY e.start_at ASC"
            elif rank_by == "date_desc":
                order_clause = "ORDER BY e.start_at DESC"
            elif rank_by == "title_asc":
                order_clause = "ORDER BY e.title ASC"
            elif rank_by == "title_desc":
                order_clause = "ORDER BY e.title DESC"
            elif rank_by == "distance":
                order_clause = "ORDER BY distance_mi NULLS LAST, e.start_at ASC"
            else:
                order_clause = "ORDER BY e.start_at ASC"

            params = {
                **base_params,
                "limit": page_size,
                "offset": (page - 1) * page_size,
                "lat": lat,
                "lon": lon,
            }
            
            sql = f"""
            set search_path=app,public;
            SELECT e.id, e.title, e.start_at, e.end_at, e.url,
                   c.name AS category, e.venue_name, e.city, e.state,
                   e.provider, e.organizer_name, e.group_type, e.noise_level,
                   CASE
                       WHEN e.lat IS NOT NULL AND e.lon IS NOT NULL THEN
                           CAST(6371 * acos(
                               cos(radians(:lat)) * cos(radians(e.lat)) *
                               cos(radians(e.lon) - radians(:lon)) +
                               sin(radians(:lat)) * sin(radians(e.lat))
                           ) * 0.621371 AS DECIMAL(10,1))
                       WHEN e.city = 'Baltimore' THEN 0.5
                       WHEN e.city ILIKE '%towson%' THEN 5.2
                       WHEN e.city ILIKE '%columbia%' THEN 12.1
                       WHEN e.city ILIKE '%annapolis%' THEN 25.8
                       WHEN e.city ILIKE '%washington%' THEN 35.2
                       ELSE 5.0
                   END AS distance_mi
            FROM events e
            {bookmark_join}
            LEFT JOIN categories c ON c.id = e.category_id
            WHERE {where_sql}
            {order_clause}
            LIMIT :limit OFFSET :offset
            """
            
            # Fetch all rows and convert to dicts immediately while connection is open
            result = conn.execute(
                text(sql),
                params,
            )
            all_rows = result.fetchall()
            rows = [dict(row._mapping) for row in all_rows]

            friend_activity_map: Dict[str, Dict[str, Any]] = {}
            if profile_id:
                friend_activity_map = _fetch_friend_event_activity(
                    profile_id,
                    [str(r["id"]) for r in rows],
                    conn=conn,
                )

            items = []
            for r in rows:
                eid = str(r["id"])
                friend_info = friend_activity_map.get(eid)
                friend_items = None
                friend_reason = None
                if friend_info:
                    friend_items = [
                        FriendActivityItem(
                            profile_id=activity["profile_id"],
                            display_name=activity.get("display_name"),
                            username=activity.get("username"),
                            status=activity["status"],
                        )
                        for activity in friend_info.get("activities", [])
                    ] or None
                    friend_reason = friend_info.get("reason")

                items.append(
                    EventOut(
                        id=eid,
                        title=r["title"],
                        start_at=r["start_at"],
                        end_at=r["end_at"],
                        url=r["url"],
                        category=r["category"] or "Other",
                        venue_name=r["venue_name"] or "TBD",
                        city=r["city"] or "Baltimore",
                        state=r["state"] or "MD",
                        provider=r["provider"],
                        organizer_name=r["organizer_name"],
                        distance_mi=float(r["distance_mi"]) if r["distance_mi"] is not None else None,
                        score=0.0,
                        explanations=None,
                        friends_attending=friend_info.get("friends_attending", 0) if friend_info else 0,
                        friends_interested=friend_info.get("friends_interested", 0) if friend_info else 0,
                        friends_attended=friend_info.get("friends_attended", 0) if friend_info else 0,
                        friends_bookmarked=friend_info.get("friends_bookmarked", 0) if friend_info else 0,
                        friend_activity=friend_items,
                        friend_recommendation_reason=friend_reason,
                    )
                )

            total_pages = (total_count + page_size - 1) // page_size
            return EventsResponse(
                items=items, total=total_count, page=page, page_size=page_size, total_pages=total_pages
            )

        # -------------------------------
        # Score-based re-ranking
        # -------------------------------
        effective_strategy = strategy or ("bandit" if profile_id else "classic")

        # Increase candidate pool to ensure diverse provider representation
        # Pull more events to avoid Ticketmaster dominating early dates
        candidate_limit = min(500, max(200, page_size * 10))
        
        # Build filter conditions for categories and noise levels
        base_score_params = {**base_params, "limit": candidate_limit, "lat": lat, "lon": lon}
        
        base_sql = f"""
        set search_path=app,public;
        SELECT e.id, e.title, e.start_at, e.end_at, e.url,
            c.name AS category, e.venue_name, e.city, e.state,
            e.provider, e.organizer_name, e.group_type, e.noise_level,
            CASE
                WHEN e.lat IS NOT NULL AND e.lon IS NOT NULL THEN
                    CAST(6371 * acos(
                        cos(radians(:lat)) * cos(radians(e.lat)) * 
                        cos(radians(e.lon) - radians(:lon)) + 
                        sin(radians(:lat)) * sin(radians(e.lat))
                    ) * 0.621371 AS DECIMAL(10,1))
                WHEN e.city = 'Baltimore' THEN 0.5
                WHEN e.city ILIKE '%towson%' THEN 5.2
                WHEN e.city ILIKE '%columbia%' THEN 12.1
                WHEN e.city ILIKE '%annapolis%' THEN 25.8
                WHEN e.city ILIKE '%washington%' THEN 35.2
                ELSE 5.0
            END AS distance_mi
        FROM events e
        {bookmark_join}
        LEFT JOIN categories c ON c.id = e.category_id
        WHERE {where_sql}
        ORDER BY e.start_at ASC, e.provider ASC
        LIMIT :limit
        """
        
        # Fetch all rows and convert to dicts immediately while connection is open
        result = conn.execute(
            text(base_sql),
            base_score_params,
        )
        all_rows = result.fetchall()
        rows = [dict(row._mapping) for row in all_rows]

        if not rows:
            return EventsResponse(items=[], total=0, page=page, page_size=page_size, total_pages=0)

        ev_ids = [str(r["id"]) for r in rows]
        friend_activity_map: Dict[str, Dict[str, Any]] = {}
        if profile_id:
            friend_activity_map = _fetch_friend_event_activity(profile_id, ev_ids, conn=conn)
        ev_matrix = load_event_interest_matrix(ev_ids)

        profile_vec: Dict[str, float] = {}
        if profile_id:
            ensure_bandit_state(profile_id)
            profile_vec = load_profile_vector(profile_id)

        A_inv = theta = alpha = None
        if effective_strategy == "bandit" and profile_id:
            A_inv, theta, alpha = load_linucb_state(profile_id)

        fb_interest_map: Dict[str, float] = fetch_feedback_interest_map(profile_id) if profile_id else {}
        fb_grouptype_map: Dict[str, float] = fetch_feedback_grouptype_map(profile_id) if profile_id else {}

        now = filters_ctx.now
        scored: List[EventOut] = []
        for r in rows:
            eid = str(r["id"])
            evec = ev_matrix.get(eid, {})

            # classic features
            recency_hours = (_as_aware_utc(r["start_at"]) - now).total_seconds() / 3600.0
            distance = float(r["distance_mi"]) if r["distance_mi"] is not None else None
            fb_component = feedback_score_for_event(evec, fb_interest_map) if profile_id else 0.0

            if effective_strategy == "bandit" and all(v is not None for v in (A_inv, theta, alpha)):
                feats = build_features_v2(
                    profile_vec,
                    evec,
                    start_at=r["start_at"],
                    city=r["city"],
                    venue_name=r["venue_name"],
                    group_type=r["group_type"],                  # may be None
                    fb_grouptype_map=fb_grouptype_map,           # {} if none
                )
                score_val = linucb_score(A_inv, theta, alpha, feats)
            else:
                score_val = classic_score(
                    profile_vec, evec, recency=recency_hours, distance=distance, feedback_component=fb_component
                )

            explanations = None
            if explain:
                explanations = build_explanations_rich(
                    event_title=r["title"],
                    event_vec=evec,
                    profile_vec=profile_vec,
                    start_at=r["start_at"],
                    city=r["city"],
                    venue_name=r["venue_name"],
                    group_type=r.get("group_type"),           # NEW
                    theta=theta,                              # can be None
                    fb_interest_map=fb_interest_map,
                    fb_grouptype_map=fb_grouptype_map,        # NEW
                )

            friend_info = friend_activity_map.get(eid) if profile_id else None
            friend_reason = None
            friend_items = None
            if friend_info:
                score_val += _friend_score_boost(friend_info)
                friend_reason = friend_info.get("reason")
                if friend_reason:
                    if explanations is None:
                        explanations = []
                    explanations.append(friend_reason)
                friend_items = [
                    FriendActivityItem(
                        profile_id=activity["profile_id"],
                        display_name=activity.get("display_name"),
                        username=activity.get("username"),
                        status=activity["status"],
                    )
                    for activity in friend_info.get("activities", [])
                ] or None

            scored.append(
                EventOut(
                    id=eid,
                    title=r["title"],
                    start_at=r["start_at"],
                    end_at=r["end_at"],
                    url=r["url"],
                    category=r["category"] or "Other",
                    venue_name=r["venue_name"] or "TBD",
                    city=r["city"] or "Baltimore",
                    state=r["state"] or "MD",
                    provider=r["provider"],
                    organizer_name=r["organizer_name"],
                    distance_mi=distance,
                    score=float(score_val),
                    explanations=explanations,
                    friends_attending=friend_info.get("friends_attending", 0) if friend_info else 0,
                    friends_interested=friend_info.get("friends_interested", 0) if friend_info else 0,
                    friends_attended=friend_info.get("friends_attended", 0) if friend_info else 0,
                    friends_bookmarked=friend_info.get("friends_bookmarked", 0) if friend_info else 0,
                    friend_activity=friend_items,
                    friend_recommendation_reason=friend_reason,
                )
            )

        scored.sort(key=lambda x: x.score, reverse=True)
        start = (page - 1) * page_size
        end = start + page_size
        page_items = scored[start:end]

        # Use filtered count if we filtered by categories
        filtered_total = len(scored) if filters_ctx.category_list else total_count
        total_pages = (filtered_total + page_size - 1) // page_size
        return EventsResponse(
            items=page_items,
            total=filtered_total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )



# ========================================
# C1/C3: COMBINED SEARCH (KEYWORD + LOCATION + DATE)
# ========================================

class CombinedSearchEventOut(BaseModel):
    """Combined search result with all optional fields"""
    id: str
    title: str
    description: Optional[str] = None
    start_time: datetime
    end_time: Optional[datetime] = None
    venue_name: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    lat: Optional[float] = None
    lon: Optional[float] = None
    formatted_address: Optional[str] = None
    category: Optional[str] = None
    provider: Optional[str] = None
    score: Optional[float] = Field(None, description="Text similarity score (0-1)")
    distance_m: Optional[float] = Field(None, description="Distance from query point in meters")


class CombinedSearchResponse(BaseModel):
    """Combined search results with pagination and performance metrics"""
    items: List[CombinedSearchEventOut]
    count: int
    filters: Dict[str, Any] = Field(default_factory=dict, description="Applied filters")
    sort: str = Field(description="Sort order applied")
    latency_ms: Optional[float] = None


# Legacy models for backward compatibility
class SearchEventOut(BaseModel):
    """Search result item with similarity score"""
    id: str
    title: str
    description: Optional[str] = None
    start_time: datetime
    end_time: Optional[datetime] = None
    venue: Optional[str] = None
    score: float


class SearchEventsResponse(BaseModel):
    """Search results with pagination and performance metrics"""
    items: List[SearchEventOut]
    count: int
    query: str
    latency_ms: Optional[float] = None


# ========================================
# C2: LOCATION-BASED SEARCH (RADIUS)
# ========================================

class NearbyEventOut(BaseModel):
    """Event result with distance from query point"""
    id: str
    title: str
    description: Optional[str] = None
    start_time: datetime
    end_time: Optional[datetime] = None
    venue_name: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    lat: Optional[float] = None
    lon: Optional[float] = None
    distance_m: float = Field(..., description="Distance from query point in meters")
    category: Optional[str] = None
    provider: Optional[str] = None


class NearbyEventsResponse(BaseModel):
    """Response for nearby events search"""
    items: List[NearbyEventOut]
    count: int
    query_lat: float
    query_lon: float
    radius_m: int
    latency_ms: Optional[float] = None


@app.get("/events/search", response_model=CombinedSearchResponse, tags=["Events", "Search"])
def search_events_combined(
    q: Optional[str] = Query(None, description="Search query string (min 2 chars)"),
    lat: Optional[float] = Query(None, description="Latitude for location-based search", ge=-90, le=90),
    lon: Optional[float] = Query(None, description="Longitude for location-based search", ge=-180, le=180),
    radius: Optional[int] = Query(None, description="Search radius in meters", ge=1, le=50000),
    start: Optional[str] = Query(None, description="Start of date range (ISO timestamp)"),
    end: Optional[str] = Query(None, description="End of date range (ISO timestamp)"),
    sort: Optional[Literal["relevance", "distance", "time"]] = Query(
        None, description="Sort order: relevance (text score), distance (closest first), time (soonest first)"
    ),
    limit: int = Query(20, ge=1, le=100, description="Maximum results to return"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
):
    """
    [C3] Combined search with text, location, and date filters.
    
    Accepts any combination of filters:
    - Text search (q): Searches title/description with trigram similarity
    - Location (lat/lon/radius): Events within radius of point
    - Date range (start/end): Events overlapping the time window
    
    Sort behavior:
    - 'relevance': Sort by text similarity (requires q)
    - 'distance': Sort by proximity (requires lat/lon)
    - 'time': Sort by start_time (default)
    - Auto-selected if not specified based on active filters
    """
    try:
        start_time = datetime.now(timezone.utc)
        
        # Normalize text query
        q_text = (q or "").strip()
        use_text = len(q_text) >= 2
        
        # Determine if geo filter is active
        use_geo = lat is not None and lon is not None and radius is not None
        
        # Auto-select sort if not specified
        if sort is None:
            if use_text:
                sort = "relevance"
            elif use_geo:
                sort = "distance"
            else:
                sort = "time"
        
        # Fallback if sort doesn't match available data
        if sort == "distance" and not use_geo:
            sort = "time"
        if sort == "relevance" and not use_text:
            sort = "time"
        
        # Build WHERE clauses
        where_clauses = ["e.start_at > :now"]  # Future events only
        params: Dict[str, Any] = {"now": datetime.now(timezone.utc)}
        
        # Text filter
        score_expr = "NULL"
        if use_text:
            where_clauses.append("(e.title ILIKE :q_pattern OR e.description ILIKE :q_pattern)")
            params["q_text"] = q_text
            params["q_pattern"] = f"%{q_text}%"
            score_expr = "GREATEST(similarity(e.title, :q_text), similarity(e.description, :q_text))"
        
        # Date range filter (overlaps logic)
        if start or end:
            start_dt = datetime.fromisoformat(start.replace('Z', '+00:00')) if start else None
            end_dt = datetime.fromisoformat(end.replace('Z', '+00:00')) if end else None
            
            if start_dt and end_dt:
                # Both bounds: event overlaps [start, end]
                where_clauses.append("(e.end_at >= :range_start AND e.start_at <= :range_end)")
                params["range_start"] = start_dt
                params["range_end"] = end_dt
            elif start_dt:
                # Only start: event ends after start
                where_clauses.append("e.end_at >= :range_start")
                params["range_start"] = start_dt
            elif end_dt:
                # Only end: event starts before end
                where_clauses.append("e.start_at <= :range_end")
                params["range_end"] = end_dt
        
        # Geo filter
        distance_expr = "NULL"
        if use_geo:
            where_clauses.append(
                "e.geom IS NOT NULL AND ST_DWithin(e.geom, ST_SetSRID(ST_MakePoint(:lon, :lat), 4326), :radius)"
            )
            params["lat"] = lat
            params["lon"] = lon
            params["radius"] = radius
            distance_expr = "ST_Distance(e.geom, ST_SetSRID(ST_MakePoint(:lon, :lat), 4326))"
        
        # Build ORDER BY
        order_parts = []
        if sort == "distance" and use_geo:
            order_parts.append("distance_m ASC")
        elif sort == "relevance" and use_text:
            order_parts.append("score DESC")
        order_parts.append("e.start_at ASC")  # Always have a tie-breaker
        
        # Build final SQL
        sql = text(f"""
            set search_path=app,public;
            SELECT 
                e.id,
                e.title,
                e.description,
                e.start_at AS start_time,
                e.end_at AS end_time,
                e.venue_name,
                e.city,
                e.state,
                e.lat,
                e.lon,
                e.street,
                e.postal_code,
                (COALESCE(e.street, '') || ' ' || COALESCE(e.city, '') || ', ' || 
                 COALESCE(e.state, '') || ' ' || COALESCE(e.postal_code, '')) AS formatted_address,
                c.name AS category,
                e.provider,
                {score_expr} AS score,
                {distance_expr} AS distance_m
            FROM events e
            LEFT JOIN categories c ON c.id = e.category_id
            WHERE {' AND '.join(where_clauses)}
            ORDER BY {', '.join(order_parts)}
            LIMIT :limit OFFSET :offset
        """)
        
        params["limit"] = limit
        params["offset"] = offset
        
        # Execute query and fetch all rows while connection is open
        with engine.begin() as conn:
            result = conn.execution_options(stream_results=False).execute(sql, params)
            all_rows = result.fetchall()
            rows = [dict(row._mapping) for row in all_rows]
        
        # Build response
        items = [
            CombinedSearchEventOut(
                id=str(r["id"]),
                title=r["title"],
                description=r.get("description"),
                start_time=r["start_time"],
                end_time=r.get("end_time"),
                venue_name=r.get("venue_name"),
                city=r.get("city"),
                state=r.get("state"),
                lat=float(r["lat"]) if r["lat"] is not None else None,
                lon=float(r["lon"]) if r["lon"] is not None else None,
                formatted_address=r.get("formatted_address", "").strip() or None,
                category=r.get("category"),
                provider=r.get("provider"),
                score=float(r["score"]) if r["score"] is not None else None,
                distance_m=float(r["distance_m"]) if r["distance_m"] is not None else None,
            )
            for r in rows
        ]
        
        duration_ms = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
        
        # Build filters summary
        filters_applied = {}
        if use_text:
            filters_applied["q"] = q_text
        if use_geo:
            filters_applied["location"] = {"lat": lat, "lon": lon, "radius_m": radius}
        if start or end:
            filters_applied["date_range"] = {"start": start, "end": end}
        
        logger.info(
            f"Combined search returned {len(items)} results in {duration_ms:.2f}ms "
            f"(filters: {list(filters_applied.keys())}, sort: {sort})"
        )
        
        return CombinedSearchResponse(
            items=items,
            count=len(items),
            filters=filters_applied,
            sort=sort,
            latency_ms=round(duration_ms, 2),
        )
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid parameter: {str(e)}")
    except Exception as e:
        logger.error(f"Combined search error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@app.get("/events/near", response_model=NearbyEventsResponse, tags=["Events", "Location"])
def search_nearby_events(
    lat: float = Query(..., description="Latitude of search center point", ge=-90, le=90),
    lon: float = Query(..., description="Longitude of search center point", ge=-180, le=180),
    radius: int = Query(5000, description="Search radius in meters", ge=1, le=50000),
    limit: int = Query(50, ge=1, le=200, description="Maximum results to return"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
):
    """
    [C2] Find events within a radius of a lat/lon point using PostGIS.
    
    Returns events within the specified radius, ordered by distance (closest first).
    Requires PostGIS extension and geom column to be populated.
    
    Args:
        lat: Latitude of search center (-90 to 90)
        lon: Longitude of search center (-180 to 180)
        radius: Search radius in meters (default: 5000m = 5km)
        limit: Maximum number of results (1-200, default: 50)
        offset: Pagination offset (default: 0)
    
    Returns:
        NearbyEventsResponse with events sorted by distance
    """
    try:
        # Log query start for performance tracking
        start_time = datetime.now(timezone.utc)
        
        # PostGIS query: ST_DWithin for radius filter, ST_Distance for ordering
        # Using SRID 4326 (WGS84) for lat/lon coordinates
        sql = text("""
            set search_path=app,public;
            SELECT 
                e.id, 
                e.title, 
                e.description,
                e.start_at AS start_time,
                e.end_at AS end_time,
                e.venue_name,
                e.city,
                e.state,
                e.lat,
                e.lon,
                c.name AS category,
                e.provider,
                ST_Distance(
                    e.geom, 
                    ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)
                ) AS distance_m
            FROM events e
            LEFT JOIN categories c ON c.id = e.category_id
            WHERE e.geom IS NOT NULL
              AND ST_DWithin(
                  e.geom, 
                  ST_SetSRID(ST_MakePoint(:lon, :lat), 4326), 
                  :radius
              )
              AND e.start_at > :now
            ORDER BY distance_m ASC, e.start_at ASC
            LIMIT :limit OFFSET :offset
        """)
        
        # Use direct connection context to fetch data before connection closes
        with engine.connect() as conn:
            result = conn.execute(
                sql, 
                {
                    "lat": lat, 
                    "lon": lon, 
                    "radius": radius, 
                    "limit": limit, 
                    "offset": offset,
                    "now": datetime.now(timezone.utc)
                }
            )
            all_rows = result.fetchall()
            rows = [dict(row._mapping) for row in all_rows]
        
        # Build response
        items = [
            NearbyEventOut(
                id=str(r["id"]),
                title=r["title"],
                description=r.get("description"),
                start_time=r["start_time"],
                end_time=r.get("end_time"),
                venue_name=r.get("venue_name"),
                city=r.get("city"),
                state=r.get("state"),
                lat=float(r["lat"]) if r["lat"] is not None else None,
                lon=float(r["lon"]) if r["lon"] is not None else None,
                distance_m=float(r["distance_m"]),
                category=r.get("category"),
                provider=r.get("provider"),
            )
            for r in rows
        ]
        
        duration_ms = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
        logger.info(
            f"Nearby search at ({lat}, {lon}) radius={radius}m returned {len(items)} results in {duration_ms:.2f}ms"
        )
        
        return NearbyEventsResponse(
            items=items,
            count=len(items),
            query_lat=lat,
            query_lon=lon,
            radius_m=radius,
            latency_ms=round(duration_ms, 2),
        )
        
    except Exception as e:
        logger.error(f"Nearby search error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Nearby search failed: {str(e)}")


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
        raise HTTPException(
            status_code=400, detail=f"Invalid UUID format in X-Profile-Id header: {x_profile_id}"
        )


@app.post("/profiles-mock", response_model=ProfileResponse, status_code=201, tags=["Profiles"])
def create_profile_mock(
    profile_data: ProfileCreate,
    x_profile_id: Optional[str] = Header(None, description="Optional profile ID to use (must be valid UUID)"),
):
    """
    [MOCK] Create a mock user profile when database is unavailable.
    """
    from datetime import datetime
    
    profile_id = uuid4()
    user_id = profile_data.user_id if profile_data.user_id else uuid4()
    email = profile_data.email if profile_data.email else f"user_{profile_id}@placeholder.com"

    # Return mock profile without database access
    return ProfileResponse(
        id=profile_id,
        user_id=user_id,
        username=profile_data.username or f"user_{str(profile_id)[:8]}",
        email=email,
        created_at=datetime.now(),
        updated_at=datetime.now(),
    )

@app.get("/profiles/search", response_model=FollowListResponse, tags=["Profiles", "Search"])
def search_profiles(
    q: Optional[str] = Query(None, description="Search query (username or email)"),
    limit: int = Query(20, ge=1, le=100, description="Maximum number of results"),
    x_profile_id: Optional[str] = Header(None, description="Current user's profile ID (to exclude from results)"),
):
    """
    Search for profiles by username or email.
    
    Returns a list of profiles matching the search query.
    Excludes the current user from results if x_profile_id is provided.
    """
    # Handle empty or missing query gracefully
    if not q or len(q.strip()) < 1:
        return FollowListResponse(items=[], total=0)
    
    search_term = f"%{q.strip().lower()}%"
    header_profile_id = _validate_profile_id_header(x_profile_id)
    
    # Build query to search by username or email
    # Use ILIKE for case-insensitive search
    query = text("""
        SET search_path = app, public;
        SELECT 
            id,
            username,
            first_name,
            last_name,
            avatar_url,
            bio,
            email
        FROM profiles
        WHERE (
            LOWER(username) LIKE :search_term
            OR LOWER(email) LIKE :search_term
        )
        AND (:exclude_id IS NULL OR id != :exclude_id)
        ORDER BY 
            CASE 
                WHEN LOWER(username) = LOWER(:exact_term) THEN 1
                WHEN LOWER(username) LIKE LOWER(:exact_term) || '%' THEN 2
                WHEN LOWER(email) = LOWER(:exact_term) THEN 3
                ELSE 4
            END,
            username ASC
        LIMIT :limit
    """)
    
    exact_term = q.strip()
    # Fetch all data while connection is open
    with engine.begin() as conn:
        result = conn.execution_options(stream_results=False).execute(
            query,
            {
                "search_term": search_term,
                "exact_term": exact_term,
                "exclude_id": header_profile_id if header_profile_id else None,
                "limit": limit,
            }
        )
        # Fetch all rows first, then convert to dictionaries while connection is still open
        # This ensures all data is fetched before the connection closes
        all_rows = result.fetchall()
        rows = [dict(row._mapping) for row in all_rows]
    
    items = [
        ProfileSummary(
            id=r["id"],
            username=r["username"] or "Unknown",
            first_name=r.get("first_name"),
            last_name=r.get("last_name"),
            avatar_url=r.get("avatar_url"),
            bio=r.get("bio"),
        )
        for r in rows
    ]
    
    return FollowListResponse(items=items, total=len(items))


@app.get("/profiles/{profile_id}", tags=["Profiles"])
def get_profile(
    profile_id: UUID,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
):
    """Get profile details including username, email, first_name, last_name"""
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    profile_result = run_sql(
        text("""
            set search_path=app,public;
            SELECT id, username, email, first_name, last_name, avatar_url
            FROM profiles
            WHERE id = :pid
        """),
        {"pid": effective_profile_id},
    )
    profile_row = profile_result.fetchone()
    profile = dict(profile_row._mapping) if profile_row else None
    
    if not profile:
        raise HTTPException(status_code=404, detail=f"Profile {effective_profile_id} not found")
    
    return {
        "id": str(profile["id"]),
        "username": profile["username"],
        "email": profile["email"],
        "first_name": profile["first_name"],
        "last_name": profile["last_name"],
        "avatar_url": profile["avatar_url"],
    }


@app.patch("/profiles/{profile_id}", tags=["Profiles"])
def update_profile(
    profile_id: UUID,
    profile_update: Dict[str, Any],
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
):
    """Update profile details (username, first_name, last_name, etc.)"""
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    # Verify profile exists
    profile_check = run_sql(
        text("set search_path=app,public; SELECT 1 FROM profiles WHERE id = :pid"),
        {"pid": effective_profile_id},
    ).fetchone()
    if not profile_check:
        raise HTTPException(status_code=404, detail=f"Profile {effective_profile_id} not found")
    
    # Build update query dynamically based on provided fields
    updates = []
    params = {"pid": effective_profile_id}
    
    if "username" in profile_update and profile_update["username"]:
        updates.append("username = :username")
        params["username"] = profile_update["username"]
    
    if "first_name" in profile_update:
        updates.append("first_name = :first_name")
        params["first_name"] = profile_update.get("first_name")
    
    if "last_name" in profile_update:
        updates.append("last_name = :last_name")
        params["last_name"] = profile_update.get("last_name")
    
    if "avatar_url" in profile_update:
        updates.append("avatar_url = :avatar_url")
        params["avatar_url"] = profile_update.get("avatar_url")
    
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")
    
    updates.append("updated_at = now()")
    
    try:
        run_sql(
            text(f"""
                set search_path=app,public;
                UPDATE profiles
                SET {', '.join(updates)}
                WHERE id = :pid
            """),
            params,
        )
        
        # Return updated profile
        updated_profile = run_sql(
            text("""
                set search_path=app,public;
                SELECT id, username, email, first_name, last_name, avatar_url
                FROM profiles
                WHERE id = :pid
            """),
            {"pid": effective_profile_id},
        )
        updated_row = updated_result.fetchone()
        updated_profile = dict(updated_row._mapping) if updated_row else None
        
        if not updated_profile:
            raise HTTPException(status_code=404, detail=f"Profile {effective_profile_id} not found")
        
        return {
            "id": str(updated_profile["id"]),
            "username": updated_profile["username"],
            "email": updated_profile["email"],
            "first_name": updated_profile["first_name"],
            "last_name": updated_profile["last_name"],
            "avatar_url": updated_profile["avatar_url"],
        }
    except Exception as e:
        logger.error(f"Failed to update profile: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to update profile: {str(e)}")


@app.post("/profiles", response_model=ProfileResponse, status_code=201, tags=["Profiles"])
def create_profile(
    profile_data: ProfileCreate,
    x_profile_id: Optional[str] = Header(None, description="Optional profile ID to use (must be valid UUID)"),
):
    """
    [B1] Create a new user profile and initialize bandit state.
    """
    # Temporary fallback to mock when database is unavailable
    try:
        # Quick database test
        run_sql(text("SELECT 1")).scalar()
    except Exception:
        # Database unavailable, use mock
        return create_profile_mock(profile_data, x_profile_id)
    
    _validate_profile_id_header(x_profile_id)

    profile_id = uuid4()
    user_id = profile_data.user_id if profile_data.user_id else uuid4()
    email = profile_data.email if profile_data.email else f"user_{profile_id}@placeholder.com"
    
    # Check if email already exists (for login scenario) - only if email is provided
    if email and email != f"user_{profile_id}@placeholder.com":
        existing_result = run_sql(
            text("set search_path=app,public; SELECT id, username FROM profiles WHERE email = :email LIMIT 1"),
            {"email": email},
        )
        existing_row = existing_result.fetchone()
        existing_profile = dict(existing_row._mapping) if existing_row else None
        
        if existing_profile:
            # Profile already exists with this email, return existing profile
            return ProfileResponse(id=str(existing_profile["id"]))
    
    # Generate username if not provided
    # Database requires username to be NOT NULL
    username = profile_data.username
    if not username:
        # Generate a unique username from email or use a default
        if email and email != f"user_{profile_id}@placeholder.com":
            # Extract username from email (before @)
            base_username = email.split('@')[0].replace('.', '_').replace('-', '_')[:50]
            username = base_username
        else:
            username = f"user_{str(profile_id)[:8]}"
    
    # Ensure username is unique by appending a suffix if needed
    # Check if username already exists
    existing_result = run_sql(
        text("set search_path=app,public; SELECT username FROM profiles WHERE username = :username LIMIT 1"),
        {"username": username},
    )
    existing_row = existing_result.fetchone()
    existing_username = dict(existing_row._mapping) if existing_row else None
    
    if existing_username:
        # Append a random suffix to make it unique
        username = f"{username}_{str(uuid4())[:8]}"

    try:
        # Insert profile
        run_sql(
            text(
                """
                set search_path=app,public;
                INSERT INTO profiles (id, user_id, username, email, created_at, updated_at)
                VALUES (:id, :user_id, :username, :email, now(), now())
                """
            ),
            {"id": profile_id, "user_id": str(user_id), "username": username, "email": email},
        )

        # Bandit state init: dim = number of interests in INTEREST_ORDER + 2 additional features
        # Bandit state init: use the full v2 feature dim
        dim = feature_dim()
        identity_matrix = [[1.0 if i == j else 0.0 for j in range(dim)] for i in range(dim)]
        zero_vector = [0.0] * dim


        run_sql(
            text(
                """
                set search_path=app,public;
                INSERT INTO bandit_state (profile_id, dim, A, B, updated_at)
                VALUES (:profile_id, :dim, :a, :b, now())
                ON CONFLICT (profile_id) DO NOTHING
                """
            ),
            {"profile_id": profile_id, "dim": dim, "a": json.dumps(identity_matrix), "b": json.dumps(zero_vector)},
        )

        return ProfileResponse(id=profile_id)
    except Exception as e:
        error_str = str(e).lower()
        # Handle duplicate email constraint violations
        if 'duplicate' in error_str or 'unique' in error_str or 'constraint' in error_str:
            # Check if it's an email constraint
            if 'email' in error_str:
                # Return existing profile if email already exists
                existing_result = run_sql(
                    text("set search_path=app,public; SELECT id FROM profiles WHERE email = :email LIMIT 1"),
                    {"email": email},
                )
                existing_row = existing_result.fetchone()
                existing_profile = dict(existing_row._mapping) if existing_row else None
                if existing_profile:
                    return ProfileResponse(id=str(existing_profile["id"]))
                raise HTTPException(status_code=409, detail="Email already exists")
        raise HTTPException(status_code=500, detail=f"Failed to create profile: {str(e)}")


@app.get("/interests-mock", response_model=List[InterestOut], tags=["Interests"])
def get_interests_mock():
    """Mock interests endpoint for when database is unavailable."""
    from uuid import uuid4
    return [
        InterestOut(id=uuid4(), slug="music", name="Music", description="Concerts, festivals, live performances", icon="🎵", color="#FF6B6B"),
        InterestOut(id=uuid4(), slug="sports", name="Sports", description="Games, matches, fitness events", icon="⚽", color="#4ECDC4"),
        InterestOut(id=uuid4(), slug="food", name="Food & Drink", description="Restaurants, tastings, food festivals", icon="🍽️", color="#45B7D1"),
        InterestOut(id=uuid4(), slug="arts", name="Arts & Theatre", description="Art exhibitions, galleries, theatre, and cultural events", icon="🎭", color="#4ECDC4"),
        InterestOut(id=uuid4(), slug="technology", name="Technology", description="Tech meetups, conferences, workshops", icon="💻", color="#FFEAA7"),
        InterestOut(id=uuid4(), slug="outdoors", name="Outdoors", description="Hiking, parks, outdoor activities", icon="🌲", color="#DDA0DD")
    ]

@app.get("/interests", response_model=List[InterestOut], tags=["Interests"])
def get_interests(x_profile_id: Optional[str] = Header(None, description="Optional profile ID (unused here)")):
    """
    [B2] Get the catalog of all available interests.
    """
    try:
        # Use real database data (database is working again)
        logger.info("Fetching real interests from database")
            
        _validate_profile_id_header(x_profile_id)

        # Check if engine is available
        if engine is None:
            logger.error("Database engine is not initialized")
            raise HTTPException(
                status_code=500, 
                detail="Database connection not available. Please check DATABASE_URL environment variable."
            )

        try:
            with engine.connect() as conn:
                rows = conn.execute(
                    text(
                        """
                        set search_path=app,public;
                        SELECT id, slug, name, description, icon, color
                        FROM interests
                        ORDER BY name
                        """
                    )
                )
            all_rows = result.fetchall()
            rows = [dict(row._mapping) for row in all_rows]

            if not rows:
                logger.warning("No interests found in database - table may be empty or not exist")
                # Return empty list instead of error - allows app to continue
                return []

            return [
                InterestOut(
                    id=r["id"],
                    slug=r["slug"] or "",
                    name=r["name"],
                    description=r["description"],
                    icon=r["icon"],
                    color=r["color"],
                )
                for r in rows
            ]
        except Exception as db_error:
            # Database-specific errors
            error_msg = str(db_error).lower()
            if "relation" in error_msg and "does not exist" in error_msg:
                logger.error(f"Database table 'interests' does not exist: {db_error}")
                raise HTTPException(
                    status_code=500,
                    detail="Database schema not initialized. Please run migrations to create the 'interests' table."
                )
            elif "tenant or user not found" in error_msg:
                logger.error(f"Supabase authentication error: {db_error}")
                raise HTTPException(
                    status_code=500,
                    detail=(
                        "Database connection failed: Invalid username or project reference. "
                        "For Supabase Transaction mode (port 6543), the username must be in format 'postgres.[project-ref]'. "
                        "Please copy the connection string directly from Supabase Dashboard → Settings → Database → Transaction mode. "
                        "See SUPABASE_CONNECTION_FIX.md for detailed instructions."
                    )
                )
            elif "could not connect" in error_msg or "connection" in error_msg or "maxclients" in error_msg:
                logger.error(f"Database connection error: {db_error}")
                detail_msg = f"Database connection failed: {str(db_error)}. Please check DATABASE_URL configuration."
                if "maxclients" in error_msg:
                    detail_msg += " Consider switching to Supabase Transaction mode (port 6543). See SUPABASE_CONNECTION_FIX.md."
                raise HTTPException(status_code=500, detail=detail_msg)
            else:
                raise
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to fetch interests: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to fetch interests: {str(e)}")



@app.put("/profiles/{profile_id}/interests", status_code=200, tags=["Profiles", "Interests"])
def update_profile_interests(
    profile_id: UUID,
    preferences: InterestPreferencesUpdate,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
    replace: bool = Query(False, description="If true, replace the entire set: remove interests not in the payload"),
):
    """
    - If replace=true: DELETE all existing interests for the profile, then insert only the ones in the payload with weight>0.
    - If replace=false:
        * weight>0  -> upsert
        * weight==0 -> delete that one interest
    """
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id

    # Ensure profile exists
    profile_rows = run_sql(
        text("set search_path=app,public; SELECT 1 FROM profiles WHERE id = :pid"),
        {"pid": effective_profile_id},
    ).all()  # Fetch immediately to avoid cursor closure issues
    if not profile_rows:
        raise HTTPException(status_code=404, detail=f"Profile {effective_profile_id} not found")

    # Resolve incoming interests to IDs
    resolved: list[tuple[UUID, float]] = []
    for item in preferences.items:
        resolved_id = None
        identifier = None

        # Prefer explicit ID when provided
        if item.id:
            identifier = str(item.id)
            rows = run_sql(
                text("set search_path=app,public; SELECT id FROM interests WHERE id = :id"),
                {"id": item.id},
            ).fetchall()  # Fetch all results immediately to avoid cursor closure issues
            if rows:
                resolved_id = rows[0][0]

        slug_value = (item.slug or "").strip() if item.slug is not None else None
        if resolved_id is None and slug_value:
            identifier = slug_value
            rows = run_sql(
                text("set search_path=app,public; SELECT id FROM interests WHERE slug = :slug"),
                {"slug": slug_value},
            ).fetchall()  # Fetch all results immediately to avoid cursor closure issues
            if rows:
                resolved_id = rows[0][0]

        if resolved_id is None:
            if identifier is None:
                raise HTTPException(status_code=422, detail="Must provide either slug or id for interest")
            raise HTTPException(status_code=422, detail=f"Interest '{identifier}' not found")

        weight = max(0.0, min(1.0, item.weight))
        resolved.append((resolved_id, weight))

    # Use a transaction to ensure atomicity when updating multiple interests
    try:
        with engine.begin() as conn:
            if replace:
                # Replace mode: clear everything, then reinsert only >0 weights
                conn.execute(
                    text("""
                        set search_path=app,public;
                        DELETE FROM user_interests WHERE profile_id = :pid
                    """),
                    {"pid": effective_profile_id},
                )
                # Insert the current selection
                for interest_id, weight in resolved:
                    if weight > 0.0:
                        conn.execute(
                            text("""
                                set search_path=app,public;
                                INSERT INTO user_interests (id, profile_id, interest_id, weight, created_at)
                                VALUES (gen_random_uuid(), :pid, :iid, :w, now())
                                ON CONFLICT (profile_id, interest_id)
                                DO UPDATE SET weight = EXCLUDED.weight
                            """),
                            {"pid": effective_profile_id, "iid": interest_id, "w": weight},
                        )
            else:
                # Incremental mode: upsert positives, delete zeros
                for interest_id, weight in resolved:
                    if weight <= 0.0:
                        conn.execute(
                            text("""
                                set search_path=app,public;
                                DELETE FROM user_interests
                                WHERE profile_id = :pid AND interest_id = :iid
                            """),
                            {"pid": effective_profile_id, "iid": interest_id},
                        )
                    else:
                        conn.execute(
                            text("""
                                set search_path=app,public;
                                INSERT INTO user_interests (id, profile_id, interest_id, weight, created_at)
                                VALUES (gen_random_uuid(), :pid, :iid, :w, now())
                                ON CONFLICT (profile_id, interest_id)
                                DO UPDATE SET weight = EXCLUDED.weight
                            """),
                            {"pid": effective_profile_id, "iid": interest_id, "w": weight},
                        )
        
        return {"message": "Interests updated successfully", "profile_id": str(effective_profile_id)}
    except Exception as e:
        logger.error(f"Error updating profile interests: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to update interests: {str(e)}")


@app.get("/profiles/{profile_id}/interests", response_model=UserInterestsResponse, tags=["Profiles", "Interests"])
def get_profile_interests(
    profile_id: UUID, x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID")
):
    """
    [B4] Get user's interest preferences.
    """
    try:
        # Use real database data (database is working again)
        logger.info(f"Fetching real profile interests for profile {profile_id}")
            
        header_profile_id = _validate_profile_id_header(x_profile_id)
        effective_profile_id = header_profile_id if header_profile_id else profile_id

        # Use a single connection for both queries to avoid pool exhaustion
        with engine.connect() as conn:
            # Check if profile exists
            profile_check = conn.execute(
                text("set search_path=app,public; SELECT 1 FROM profiles WHERE id = :pid"),
                {"pid": effective_profile_id},
            ).fetchone()
            
            if not profile_check:
                # Profile doesn't exist yet, return empty interests (not an error)
                logger.info(f"Profile {effective_profile_id} not found, returning empty interests")
                return UserInterestsResponse(interests=[])

        # Use a connection context to ensure proper result handling
        with engine.connect() as conn:
            result = conn.execute(
                text(
                    """
                    set search_path=app,public;
                    SELECT i.id, i.slug, i.name, ui.weight
                    FROM user_interests ui
                    JOIN interests i ON i.id = ui.interest_id
                    WHERE ui.profile_id = :pid
                    ORDER BY ui.weight DESC, i.name
                """
                ),
                {"pid": effective_profile_id},
            )
            all_rows = result.fetchall()
            rows = [dict(row._mapping) for row in all_rows]

            interests = [
                UserInterestOut(
                    id=str(r["id"]),
                    slug=r["slug"] or "",
                    name=r["name"],
                    weight=float(r["weight"]),
                )
                for r in rows
            ]
        return UserInterestsResponse(interests=interests)
    except HTTPException:
        # Re-raise HTTP exceptions (like 404) as-is
        raise
    except Exception as e:
        logger.error(f"Error fetching profile interests: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to fetch profile interests: {str(e)}")


# === Follow/Following Endpoints ===
@app.post("/profiles/{profile_id}/follow/{target_profile_id}", status_code=200, tags=["Profiles", "Follow"])
def follow_user(
    profile_id: UUID,
    target_profile_id: UUID,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
):
    """
    Send a follow request to a user.
    
    Creates a follow request that requires approval from the target user.
    Returns an error if trying to follow yourself, if already following, or if a request already exists.
    """
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    # Prevent self-following
    if effective_profile_id == target_profile_id:
        raise HTTPException(status_code=400, detail="Cannot follow yourself")
    
    # Verify both profiles exist
    profile_check = run_sql(
        text("set search_path=app,public; SELECT 1 FROM profiles WHERE id = :pid"),
        {"pid": effective_profile_id},
    ).fetchone()
    if not profile_check:
        raise HTTPException(status_code=404, detail=f"Profile {effective_profile_id} not found")
    
    target_check = run_sql(
        text("set search_path=app,public; SELECT 1 FROM profiles WHERE id = :pid"),
        {"pid": target_profile_id},
    ).fetchone()
    if not target_check:
        raise HTTPException(status_code=404, detail=f"Profile {target_profile_id} not found")
    
    # Check if already following (approved)
    existing_follow = run_sql(
        text("set search_path=app,public; SELECT 1 FROM follows WHERE follower_id = :fid AND following_id = :tid AND status = 'approved'"),
        {"fid": effective_profile_id, "tid": target_profile_id},
    ).fetchone()
    if existing_follow:
        raise HTTPException(status_code=400, detail="Already following this user")
    
    # Check if request already exists
    existing_request = run_sql(
        text("set search_path=app,public; SELECT id, status FROM follow_requests WHERE requester_id = :fid AND target_id = :tid"),
        {"fid": effective_profile_id, "tid": target_profile_id},
    ).fetchone()
    if existing_request:
        if existing_request[1] == 'pending':
            raise HTTPException(status_code=400, detail="Follow request already pending")
        elif existing_request[1] == 'rejected':
            raise HTTPException(status_code=400, detail="Follow request was rejected. Please wait before requesting again.")
    
    # Create follow request
    try:
        with engine.begin() as conn:
            result = conn.execute(
                text("""
                    set search_path=app,public;
                    INSERT INTO follow_requests (requester_id, target_id, status, created_at, updated_at)
                    VALUES (:fid, :tid, 'pending', now(), now())
                    RETURNING id
                """),
                {"fid": effective_profile_id, "tid": target_profile_id},
            )
            request_id = result.scalar_one()
        
        return {
            "message": "Follow request sent. Waiting for approval.",
            "request_id": str(request_id),
            "requester_id": str(effective_profile_id),
            "target_id": str(target_profile_id),
            "status": "pending"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to send follow request: {str(e)}")


@app.post("/profiles/{profile_id}/follow-requests/{request_id}/approve", status_code=200, tags=["Profiles", "Follow"])
def approve_follow_request(
    profile_id: UUID,
    request_id: UUID,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
):
    """
    Approve a follow request.
    
    Only the target user (the one being followed) can approve the request.
    This creates an approved follow relationship.
    """
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    # Get the request and verify it exists and belongs to this user
    with engine.begin() as conn:
        result = conn.execute(
            text("""
                set search_path=app,public;
                SELECT requester_id, target_id, status
                FROM follow_requests
                WHERE id = :req_id AND target_id = :pid
            """),
            {"req_id": request_id, "pid": effective_profile_id},
        )
        request_data = result.fetchone()
        
        if not request_data:
            raise HTTPException(status_code=404, detail="Follow request not found or you don't have permission to approve it")
        
        requester_id, target_id, status = request_data
        
        if status != 'pending':
            raise HTTPException(status_code=400, detail=f"Follow request is already {status}")
        
        # Update request status to approved
        conn.execute(
            text("""
                set search_path=app,public;
                UPDATE follow_requests
                SET status = 'approved', updated_at = now()
                WHERE id = :req_id
            """),
            {"req_id": request_id},
        )
        
        # Create approved follow relationship
        conn.execute(
            text("""
                set search_path=app,public;
                INSERT INTO follows (id, follower_id, following_id, status, created_from_request_id, created_at)
                VALUES (gen_random_uuid(), :fid, :tid, 'approved', :req_id, now())
                ON CONFLICT (follower_id, following_id) DO UPDATE
                SET status = 'approved', created_from_request_id = :req_id
            """),
            {"fid": requester_id, "tid": target_id, "req_id": request_id},
        )
        
        # Create reciprocal follow so both users can view each other's activity
        conn.execute(
            text("""
                set search_path=app,public;
                INSERT INTO follows (id, follower_id, following_id, status, created_from_request_id, created_at)
                VALUES (gen_random_uuid(), :tid, :fid, 'approved', :req_id, now())
                ON CONFLICT (follower_id, following_id) DO UPDATE
                SET status = 'approved', created_from_request_id = :req_id
            """),
            {"fid": requester_id, "tid": target_id, "req_id": request_id},
        )
    
    return {
        "message": "Follow request approved",
        "request_id": str(request_id),
        "requester_id": str(requester_id),
        "target_id": str(target_id),
        "status": "approved"
    }


@app.post("/profiles/{profile_id}/follow-requests/{request_id}/reject", status_code=200, tags=["Profiles", "Follow"])
def reject_follow_request(
    profile_id: UUID,
    request_id: UUID,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
):
    """
    Reject a follow request.
    
    Only the target user (the one being followed) can reject the request.
    """
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    # Get the request and verify it exists and belongs to this user
    with engine.begin() as conn:
        result = conn.execute(
            text("""
                set search_path=app,public;
                SELECT requester_id, target_id, status
                FROM follow_requests
                WHERE id = :req_id AND target_id = :pid
            """),
            {"req_id": request_id, "pid": effective_profile_id},
        )
        request_data = result.fetchone()
        
        if not request_data:
            raise HTTPException(status_code=404, detail="Follow request not found or you don't have permission to reject it")
        
        requester_id, target_id, status = request_data
        
        if status != 'pending':
            raise HTTPException(status_code=400, detail=f"Follow request is already {status}")
        
        # Update request status to rejected
        conn.execute(
            text("""
                set search_path=app,public;
                UPDATE follow_requests
                SET status = 'rejected', updated_at = now()
                WHERE id = :req_id
            """),
            {"req_id": request_id},
        )
    
    return {
        "message": "Follow request rejected",
        "request_id": str(request_id),
        "requester_id": str(requester_id),
        "target_id": str(target_id),
        "status": "rejected"
    }


@app.get("/profiles/{profile_id}/follow-requests", tags=["Profiles", "Follow"])
def get_follow_requests(
    profile_id: UUID,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
    type: str = Query("received", description="Type of requests: 'received' (incoming) or 'sent' (outgoing)"),
):
    """
    Get follow requests for a profile.
    
    Returns pending follow requests - either received (incoming) or sent (outgoing).
    """
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    if type not in ['received', 'sent']:
        raise HTTPException(status_code=400, detail="Type must be 'received' or 'sent'")
    
    # Get follow requests
    with engine.begin() as conn:
        if type == 'received':
            # Incoming requests (where this user is the target)
            result = conn.execute(
                text("""
                    set search_path=app,public;
                    SELECT fr.id, fr.requester_id, fr.target_id, fr.status, fr.created_at,
                           p.username, p.first_name, p.last_name, p.avatar_url, p.bio
                    FROM follow_requests fr
                    JOIN profiles p ON p.id = fr.requester_id
                    WHERE fr.target_id = :pid AND fr.status = 'pending'
                    ORDER BY fr.created_at DESC
                """),
                {"pid": effective_profile_id},
            )
        else:
            # Outgoing requests (where this user is the requester)
            result = conn.execute(
                text("""
                    set search_path=app,public;
                    SELECT fr.id, fr.requester_id, fr.target_id, fr.status, fr.created_at,
                           p.username, p.first_name, p.last_name, p.avatar_url, p.bio
                    FROM follow_requests fr
                    JOIN profiles p ON p.id = fr.target_id
                    WHERE fr.requester_id = :pid AND fr.status = 'pending'
                    ORDER BY fr.created_at DESC
                """),
                {"pid": effective_profile_id},
            )
        
        all_rows = result.fetchall()
        rows = [dict(row._mapping) for row in all_rows]
    
    items = [
        {
            "request_id": str(r["id"]),
            "profile": {
                "id": str(r["requester_id"] if type == 'received' else r["target_id"]),
                "username": r["username"],
                "first_name": r.get("first_name"),
                "last_name": r.get("last_name"),
                "avatar_url": r.get("avatar_url"),
                "bio": r.get("bio"),
            },
            "status": r["status"],
            "created_at": r["created_at"].isoformat() if r["created_at"] else None,
        }
        for r in rows
    ]
    
    return {"items": items, "total": len(items)}


@app.delete("/profiles/{profile_id}/follow/{target_profile_id}", status_code=200, tags=["Profiles", "Follow"])
def unfollow_user(
    profile_id: UUID,
    target_profile_id: UUID,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
):
    """
    Unfollow a user.
    
    Removes both directions of the follow relationship and cleans up follow requests.
    """
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    # Check if following relationship exists
    with engine.begin() as conn:
        existing = conn.execute(
            text("set search_path=app,public; SELECT 1 FROM follows WHERE follower_id = :fid AND following_id = :tid"),
            {"fid": effective_profile_id, "tid": target_profile_id},
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Not following this user")
        
        # Remove both directions of follow relationship (mutual follows)
        try:
            conn.execute(
                text("""
                    set search_path=app,public;
                    DELETE FROM follows
                    WHERE (follower_id = :fid AND following_id = :tid)
                       OR (follower_id = :tid AND following_id = :fid)
                """),
                {"fid": effective_profile_id, "tid": target_profile_id},
            )
            
            # Delete associated follow requests to allow re-following
            conn.execute(
                text("""
                    set search_path=app,public;
                    DELETE FROM follow_requests
                    WHERE (requester_id = :fid AND target_id = :tid)
                       OR (requester_id = :tid AND target_id = :fid)
                """),
                {"fid": effective_profile_id, "tid": target_profile_id},
            )
            
            return {
                "message": "Successfully unfollowed user", 
                "follower_id": str(effective_profile_id), 
                "following_id": str(target_profile_id)
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to unfollow user: {str(e)}")


@app.get("/profiles/{profile_id}/following/activity", tags=["Profiles", "Activity"])
def get_following_activity(
    profile_id: UUID,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
    limit: int = Query(20, ge=1, le=100, description="Number of activities to return"),
):
    """
    Get activity from users that the profile is following.
    Returns aggregated activity including:
    - Events followed users are interested in
    - Events followed users are attending
    - Events followed users have bookmarked
    """
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    # Verify profile exists
    profile_check = run_sql(
        text("set search_path=app,public; SELECT 1 FROM profiles WHERE id = :pid"),
        {"pid": effective_profile_id},
    ).fetchone()
    if not profile_check:
        raise HTTPException(status_code=404, detail=f"Profile {effective_profile_id} not found")
    
    now = datetime.now(timezone.utc)
    
    # Get activity from followed users (only approved follows)
    # This includes: bookmarks, interested events, attending events
    with engine.begin() as conn:
        result = conn.execution_options(stream_results=False).execute(
            text("""
                set search_path=app,public;
                SELECT DISTINCT
                    p.id AS user_id,
                    p.username,
                    p.first_name,
                    p.last_name,
                    p.avatar_url,
                    e.id AS event_id,
                    e.title,
                    e.start_at,
                    e.end_at,
                    e.url,
                    c.name AS category,
                    e.venue_name,
                    e.city,
                    e.state,
                    e.provider,
                    e.organizer_name,
                    e.group_type,
                    e.noise_level,
                    CASE
                        WHEN b.id IS NOT NULL THEN 'bookmarked'
                        WHEN a.status = 'interested' THEN 'interested'
                        WHEN a.status = 'attending' AND e.start_at > :now THEN 'attending'
                        WHEN a.status = 'attended' OR (a.status = 'attending' AND e.start_at <= :now) THEN 'attended'
                        ELSE 'unknown'
                    END AS activity_type,
                    COALESCE(b.created_at, a.created_at) AS activity_at
                FROM follows f
                JOIN profiles p ON p.id = f.following_id
                LEFT JOIN bookmarks b ON b.profile_id = p.id
                LEFT JOIN attendance a ON a.profile_id = p.id
                LEFT JOIN events e ON e.id = COALESCE(b.event_id, a.event_id)
                LEFT JOIN categories c ON c.id = e.category_id
                WHERE f.follower_id = :pid
                  AND f.status = 'approved'
                  AND e.id IS NOT NULL
                ORDER BY activity_at DESC, e.start_at ASC
                LIMIT :limit
            """),
            {"pid": effective_profile_id, "now": now, "limit": limit},
        )
        all_rows = result.fetchall()
        activity = [dict(row._mapping) for row in all_rows]
    
    return {
        "profile_id": str(effective_profile_id),
        "activities": activity,
        "total": len(activity),
    }


@app.get("/profiles/{profile_id}/following", response_model=FollowListResponse, tags=["Profiles", "Follow"])
def get_following(
    profile_id: UUID,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of items to return"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
):
    """
    Get list of users that a profile is following.
    
    Returns a paginated list of profiles that the specified profile follows.
    """
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    # Verify profile exists and get following list - all within same connection
    with engine.begin() as conn:
        # Verify profile exists
        profile_check = conn.execute(
            text("set search_path=app,public; SELECT 1 FROM profiles WHERE id = :pid"),
            {"pid": effective_profile_id},
        ).fetchone()
        if not profile_check:
            raise HTTPException(status_code=404, detail=f"Profile {effective_profile_id} not found")
        result = conn.execution_options(stream_results=False).execute(
            text("""
                set search_path=app,public;
                SELECT p.id, p.username, p.first_name, p.last_name, p.avatar_url, p.bio
                FROM follows f
                JOIN profiles p ON p.id = f.following_id
                WHERE f.follower_id = :pid AND f.status = 'approved'
                ORDER BY f.created_at DESC
                LIMIT :limit OFFSET :offset
            """),
            {"pid": effective_profile_id, "limit": limit, "offset": offset},
        )
        # Fetch all rows first, then convert to dictionaries while connection is still open
        # This ensures all data is fetched before the connection closes
        all_rows = result.fetchall()
        rows = [dict(row._mapping) for row in all_rows]
        
        # Get total count
        count_result = conn.execute(
            text("set search_path=app,public; SELECT COUNT(*) FROM follows WHERE follower_id = :pid AND status = 'approved'"),
            {"pid": effective_profile_id},
        )
        total_count = count_result.scalar_one()
    
    items = [
        ProfileSummary(
            id=r["id"],
            username=r["username"],
            first_name=r["first_name"],
            last_name=r["last_name"],
            avatar_url=r["avatar_url"],
            bio=r["bio"],
        )
        for r in rows
    ]
    
    return FollowListResponse(items=items, total=total_count)


@app.get("/profiles/{profile_id}/followers", response_model=FollowListResponse, tags=["Profiles", "Follow"])
def get_followers(
    profile_id: UUID,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of items to return"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
):
    """
    Get list of users that follow a profile.
    
    Returns a paginated list of profiles that follow the specified profile.
    """
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    # Verify profile exists and get followers list - all within same connection
    with engine.begin() as conn:
        # Verify profile exists
        profile_check = conn.execute(
            text("set search_path=app,public; SELECT 1 FROM profiles WHERE id = :pid"),
            {"pid": effective_profile_id},
        ).fetchone()
        if not profile_check:
            raise HTTPException(status_code=404, detail=f"Profile {effective_profile_id} not found")
        result = conn.execution_options(stream_results=False).execute(
            text("""
                set search_path=app,public;
                SELECT p.id, p.username, p.first_name, p.last_name, p.avatar_url, p.bio
                FROM follows f
                JOIN profiles p ON p.id = f.follower_id
                WHERE f.following_id = :pid AND f.status = 'approved'
                ORDER BY f.created_at DESC
                LIMIT :limit OFFSET :offset
            """),
            {"pid": effective_profile_id, "limit": limit, "offset": offset},
        )
        # Fetch all rows first, then convert to dictionaries while connection is still open
        # This ensures all data is fetched before the connection closes
        all_rows = result.fetchall()
        rows = [dict(row._mapping) for row in all_rows]
        
        # Get total count
        count_result = conn.execute(
            text("set search_path=app,public; SELECT COUNT(*) FROM follows WHERE following_id = :pid AND status = 'approved'"),
            {"pid": effective_profile_id},
        )
        total_count = count_result.scalar_one()
    
    items = [
        ProfileSummary(
            id=r["id"],
            username=r["username"],
            first_name=r["first_name"],
            last_name=r["last_name"],
            avatar_url=r["avatar_url"],
            bio=r["bio"],
        )
        for r in rows
    ]
    
    return FollowListResponse(items=items, total=total_count)


@app.get("/profiles/{profile_id}/follow-status/{target_profile_id}", tags=["Profiles", "Follow"])
def get_follow_status(
    profile_id: UUID,
    target_profile_id: UUID,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
):
    """
    Check if a profile is following another profile.
    
    Returns the follow status and relationship information.
    """
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    # Check all status in one connection to avoid cursor issues
    with engine.begin() as conn:
        # Check if following (approved only)
        is_following = conn.execute(
            text("set search_path=app,public; SELECT 1 FROM follows WHERE follower_id = :fid AND following_id = :tid AND status = 'approved'"),
            {"fid": effective_profile_id, "tid": target_profile_id},
        ).fetchone()
        
        # Check if being followed (approved only)
        is_followed_by = conn.execute(
            text("set search_path=app,public; SELECT 1 FROM follows WHERE follower_id = :tid AND following_id = :fid AND status = 'approved'"),
            {"fid": effective_profile_id, "tid": target_profile_id},
        ).fetchone()
        
        # Check if there's a pending request
        pending_request = conn.execute(
            text("set search_path=app,public; SELECT 1 FROM follow_requests WHERE requester_id = :fid AND target_id = :tid AND status = 'pending'"),
            {"fid": effective_profile_id, "tid": target_profile_id},
        ).fetchone()
    
    return {
        "is_following": bool(is_following),
        "is_followed_by": bool(is_followed_by),
        "is_mutual": bool(is_following and is_followed_by),
        "has_pending_request": bool(pending_request),
    }


# === User Activity Endpoints ===
@app.get("/profiles/{profile_id}/activity", tags=["Profiles", "Activity"])
def get_user_activity(
    profile_id: UUID,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
):
    """
    Get a user's activity including:
    - Bookmarked events
    - Events they're interested in
    - Events they're attending
    - Events they've attended
    """
    try:
        header_profile_id = _validate_profile_id_header(x_profile_id)
        effective_profile_id = header_profile_id if header_profile_id else profile_id
        
        now = datetime.now(timezone.utc)
        
        # Use a single connection context for all queries
        with engine.connect() as conn:
            # Verify profile exists
            profile_check = conn.execute(
                text("set search_path=app,public; SELECT 1 FROM profiles WHERE id = :pid"),
                {"pid": effective_profile_id},
            ).fetchone()
            if not profile_check:
                raise HTTPException(status_code=404, detail=f"Profile {effective_profile_id} not found")
            
            # Get bookmarked events - fetch and convert to dicts immediately
            bookmarked_result = conn.execute(
                text("""
                    set search_path=app,public;
                    SELECT e.id, e.title, e.start_at, e.end_at, e.url,
                           c.name AS category, e.venue_name, e.city, e.state,
                           e.provider, e.organizer_name, e.group_type, e.noise_level,
                           b.created_at AS bookmarked_at
                    FROM bookmarks b
                    JOIN events e ON e.id = b.event_id
                    LEFT JOIN categories c ON c.id = e.category_id
                    WHERE b.profile_id = :pid
                    ORDER BY b.created_at DESC
                """),
                {"pid": effective_profile_id},
            )
            bookmarked_all = bookmarked_result.fetchall()
            bookmarked_events = [dict(row._mapping) for row in bookmarked_all]
            
            # Get interested events (status = 'interested')
            interested_result = conn.execute(
                text("""
                    set search_path=app,public;
                    SELECT e.id, e.title, e.start_at, e.end_at, e.url,
                           c.name AS category, e.venue_name, e.city, e.state,
                           e.provider, e.organizer_name, e.group_type, e.noise_level,
                           a.status, a.created_at AS marked_at
                    FROM attendance a
                    JOIN events e ON e.id = a.event_id
                    LEFT JOIN categories c ON c.id = e.category_id
                    WHERE a.profile_id = :pid AND a.status = 'interested'
                    ORDER BY e.start_at ASC
                """),
                {"pid": effective_profile_id},
            )
            interested_all = interested_result.fetchall()
            interested_events = [dict(row._mapping) for row in interested_all]
            
            # Get attending events (status = 'attending', future events)
            attending_result = conn.execute(
                text("""
                    set search_path=app,public;
                    SELECT e.id, e.title, e.start_at, e.end_at, e.url,
                           c.name AS category, e.venue_name, e.city, e.state,
                           e.provider, e.organizer_name, e.group_type, e.noise_level,
                           a.status, a.created_at AS marked_at
                    FROM attendance a
                    JOIN events e ON e.id = a.event_id
                    LEFT JOIN categories c ON c.id = e.category_id
                    WHERE a.profile_id = :pid AND a.status = 'attending' AND e.start_at > :now
                    ORDER BY e.start_at ASC
                """),
                {"pid": effective_profile_id, "now": now},
            )
            attending_all = attending_result.fetchall()
            attending_events = [dict(row._mapping) for row in attending_all]
            
            # Get attended events (status = 'attended' or past events with status = 'attending')
            attended_result = conn.execute(
                text("""
                    set search_path=app,public;
                    SELECT e.id, e.title, e.start_at, e.end_at, e.url,
                           c.name AS category, e.venue_name, e.city, e.state,
                           e.provider, e.organizer_name, e.group_type, e.noise_level,
                           a.status, a.created_at AS marked_at
                    FROM attendance a
                    JOIN events e ON e.id = a.event_id
                    LEFT JOIN categories c ON c.id = e.category_id
                    WHERE a.profile_id = :pid 
                      AND (a.status = 'attended' OR (a.status = 'attending' AND e.start_at <= :now))
                    ORDER BY e.start_at DESC
                """),
                {"pid": effective_profile_id, "now": now},
            )
            attended_all = attended_result.fetchall()
            attended_events = [dict(row._mapping) for row in attended_all]
            
            # Convert UUIDs to strings in all event dictionaries
            def convert_event_dict(row):
                d = dict(row)
                if "id" in d and d["id"] is not None:
                    d["id"] = str(d["id"])
                return d
            
            return {
                "profile_id": str(effective_profile_id),
                "bookmarked": [convert_event_dict(r) for r in bookmarked_events],
                "interested": [convert_event_dict(r) for r in interested_events],
                "attending": [convert_event_dict(r) for r in attending_events],
                "attended": [convert_event_dict(r) for r in attended_events],
            }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching user activity: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to get user activity: {str(e)}")


@app.get("/profiles/{profile_id}/following/activity", tags=["Profiles", "Activity"])
def get_following_activity(
    profile_id: UUID,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
    limit: int = Query(20, ge=1, le=100, description="Number of activities to return"),
):
    """
    Get activity from users that the profile is following.
    Returns aggregated activity including:
    - Events followed users are interested in
    - Events followed users are attending
    - Events followed users have bookmarked
    """
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    # Verify profile exists
    profile_check = run_sql(
        text("set search_path=app,public; SELECT 1 FROM profiles WHERE id = :pid"),
        {"pid": effective_profile_id},
    ).fetchone()
    if not profile_check:
        raise HTTPException(status_code=404, detail=f"Profile {effective_profile_id} not found")
    
    now = datetime.now(timezone.utc)
    
    # Get activity from followed users (only approved follows)
    # This includes: bookmarks, interested events, attending events
    with engine.begin() as conn:
        result = conn.execution_options(stream_results=False).execute(
            text("""
                set search_path=app,public;
                SELECT DISTINCT
                    p.id AS user_id,
                    p.username,
                    p.first_name,
                    p.last_name,
                    p.avatar_url,
                    e.id AS event_id,
                    e.title,
                    e.start_at,
                    e.end_at,
                    e.url,
                    c.name AS category,
                    e.venue_name,
                    e.city,
                    e.state,
                    e.provider,
                    e.organizer_name,
                    e.group_type,
                    e.noise_level,
                    CASE
                        WHEN b.id IS NOT NULL THEN 'bookmarked'
                        WHEN a.status = 'interested' THEN 'interested'
                        WHEN a.status = 'attending' AND e.start_at > :now THEN 'attending'
                        WHEN a.status = 'attended' OR (a.status = 'attending' AND e.start_at <= :now) THEN 'attended'
                        ELSE 'unknown'
                    END AS activity_type,
                    COALESCE(b.created_at, a.created_at) AS activity_at
                FROM follows f
                JOIN profiles p ON p.id = f.following_id
                LEFT JOIN bookmarks b ON b.profile_id = p.id
                LEFT JOIN attendance a ON a.profile_id = p.id
                LEFT JOIN events e ON e.id = COALESCE(b.event_id, a.event_id)
                LEFT JOIN categories c ON c.id = e.category_id
                WHERE f.follower_id = :pid
                  AND f.status = 'approved'
                  AND e.id IS NOT NULL
                ORDER BY activity_at DESC, e.start_at ASC
                LIMIT :limit
            """),
            {"pid": effective_profile_id, "now": now, "limit": limit},
        )
        all_rows = result.fetchall()
        activity = [dict(row._mapping) for row in all_rows]
    
    return {
        "profile_id": str(effective_profile_id),
        "activities": activity,
        "total": len(activity),
    }


# === Bookmarks and Attendance Endpoints ===
@app.post("/profiles/{profile_id}/bookmarks/{event_id}", status_code=200, tags=["Profiles", "Bookmarks"])
def add_bookmark(
    profile_id: UUID,
    event_id: str,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
):
    """Bookmark an event for a user"""
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    # Add bookmark (upsert) - database constraints will handle invalid IDs
    try:
        run_sql(
            text("""
                set search_path=app,public;
                INSERT INTO bookmarks (id, profile_id, event_id, created_at)
                SELECT gen_random_uuid(), :pid, id, now()
                FROM events WHERE id::text = :eid
                ON CONFLICT (profile_id, event_id) DO NOTHING
            """),
            {"pid": effective_profile_id, "eid": event_id},
        )
        return {"message": "Event bookmarked successfully", "profile_id": str(effective_profile_id), "event_id": str(event_id)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to bookmark event: {str(e)}")


@app.get("/profiles/{profile_id}/bookmarks/{event_id}", tags=["Profiles", "Bookmarks"])
def check_bookmark(
    profile_id: UUID,
    event_id: str,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
):
    """Check if an event is bookmarked for a user"""
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    bookmark = run_sql(
        text("""
            set search_path=app,public;
            SELECT 1 FROM bookmarks
            WHERE profile_id = :pid AND event_id::text = :eid
        """),
        {"pid": effective_profile_id, "eid": event_id},
    ).fetchone()
    
    bookmark_exists = bookmark is not None
    return {"is_bookmarked": bookmark_exists}


@app.delete("/profiles/{profile_id}/bookmarks/{event_id}", status_code=200, tags=["Profiles", "Bookmarks"])
def remove_bookmark(
    profile_id: UUID,
    event_id: str,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
):
    """Remove a bookmark for a user"""
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    result = run_sql(
        text("""
            set search_path=app,public;
            DELETE FROM bookmarks
            WHERE profile_id = :pid AND event_id::text = :eid
        """),
        {"pid": effective_profile_id, "eid": event_id},
    )
    
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Bookmark not found")
    
    return {"message": "Bookmark removed successfully", "profile_id": str(effective_profile_id), "event_id": str(event_id)}


@app.post("/profiles/{profile_id}/attendance/{event_id}", status_code=200, tags=["Profiles", "Attendance"])
def set_attendance(
    profile_id: UUID,
    event_id: str,
    status: str = Query(..., description="Attendance status: 'interested', 'attending', or 'attended'"),
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
):
    """Set attendance status for an event"""
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    if status not in ['interested', 'attending', 'attended']:
        raise HTTPException(status_code=400, detail="Status must be 'interested', 'attending', or 'attended'")
    
    # Verify profile and event exist
    profile_check = run_sql(
        text("set search_path=app,public; SELECT 1 FROM profiles WHERE id = :pid"),
        {"pid": effective_profile_id},
    ).fetchone()
    if not profile_check:
        raise HTTPException(status_code=404, detail=f"Profile {effective_profile_id} not found")
    
    event_check = run_sql(
        text("set search_path=app,public; SELECT 1 FROM events WHERE id::text = :eid"),
        {"eid": event_id},
    ).fetchone()
    if not event_check:
        raise HTTPException(status_code=404, detail=f"Event {event_id} not found")
    
    # Upsert attendance
    try:
        run_sql(
            text("""
                set search_path=app,public;
                INSERT INTO attendance (id, profile_id, event_id, status, created_at, updated_at)
                SELECT gen_random_uuid(), :pid, id, :status, now(), now()
                FROM events WHERE id::text = :eid
                ON CONFLICT (profile_id, event_id)
                DO UPDATE SET status = EXCLUDED.status, updated_at = now()
            """),
            {"pid": effective_profile_id, "eid": event_id, "status": status},
        )
        return {"message": f"Attendance set to '{status}'", "profile_id": str(effective_profile_id), "event_id": str(event_id), "status": status}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to set attendance: {str(e)}")


@app.delete("/profiles/{profile_id}/attendance/{event_id}", status_code=200, tags=["Profiles", "Attendance"])
def remove_attendance(
    profile_id: UUID,
    event_id: UUID,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
):
    """Remove attendance/RSVP for an event"""
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    try:
        result = run_sql(
            text("""
                set search_path=app,public;
                DELETE FROM attendance 
                WHERE profile_id = :pid AND event_id = :eid
            """),
            {"pid": effective_profile_id, "eid": event_id},
        )
        
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="Attendance record not found")
        
        return {"message": "Attendance removed successfully", "profile_id": str(effective_profile_id), "event_id": str(event_id)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to remove attendance: {str(e)}")


# === Reminders Endpoints ===
class ReminderCreate(BaseModel):
    """Request body for creating a reminder"""
    reminder_minutes: int = Field(
        24 * 60,
        ge=1,
        description="Minutes before event start to send reminder (default: 24 hours)",
    )


class ReminderResponse(BaseModel):
    """Response for reminder operations"""
    id: UUID
    profile_id: UUID
    event_id: str
    reminder_minutes: int
    notified: bool
    created_at: datetime
    updated_at: datetime


@app.post("/profiles/{profile_id}/reminders/{event_id}", status_code=200, response_model=ReminderResponse, tags=["Profiles", "Reminders"])
def add_reminder(
    profile_id: UUID,
    event_id: str,
    reminder: ReminderCreate,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
):
    """Create or update a reminder for an event"""
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    # Verify profile and event exist
    profile_check = run_sql(
        text("set search_path=app,public; SELECT 1 FROM profiles WHERE id = :pid"),
        {"pid": effective_profile_id},
    ).fetchone()
    if not profile_check:
        raise HTTPException(status_code=404, detail=f"Profile {effective_profile_id} not found")
    
    event_result = run_sql(
        text("set search_path=app,public; SELECT id, start_at FROM events WHERE id::text = :eid"),
        {"eid": event_id},
    )
    event_row = event_result.fetchone()
    event_check = dict(event_row._mapping) if event_row else None
    if not event_check:
        raise HTTPException(status_code=404, detail=f"Event {event_id} not found")
    
    # Check if event is in the past
    event_start = event_check["start_at"]
    if isinstance(event_start, str):
        event_start = datetime.fromisoformat(event_start.replace('Z', '+00:00'))
    
    # Compare with current time
    now = datetime.now(timezone.utc)
    if isinstance(event_start, datetime):
        if event_start.tzinfo is None:
            event_start = event_start.replace(tzinfo=timezone.utc)
        if event_start < now:
            raise HTTPException(status_code=400, detail="Cannot set reminder for past events")
    
    # Upsert reminder
    try:
        result = run_sql_first(
            text("""
                set search_path=app,public;
                INSERT INTO reminders (id, profile_id, event_id, reminder_minutes, notified, created_at, updated_at)
                SELECT gen_random_uuid(), :pid, id, :minutes, false, now(), now()
                FROM events WHERE id::text = :eid
                ON CONFLICT (profile_id, event_id)
                DO UPDATE SET 
                    reminder_minutes = EXCLUDED.reminder_minutes,
                    notified = false,
                    updated_at = now()
                RETURNING id, profile_id, event_id, reminder_minutes, notified, created_at, updated_at
            """),
            {"pid": effective_profile_id, "eid": event_id, "minutes": reminder.reminder_minutes},
        )
        
        if not result:
            raise HTTPException(status_code=500, detail="Failed to create reminder")
        
        return ReminderResponse(
            id=result["id"],
            profile_id=result["profile_id"],
            event_id=str(result["event_id"]),
            reminder_minutes=result["reminder_minutes"],
            notified=result["notified"],
            created_at=result["created_at"],
            updated_at=result["updated_at"],
        )
    except Exception as e:
        logger.error(f"Error creating reminder: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to create reminder: {str(e)}")


@app.get("/profiles/{profile_id}/reminders/{event_id}", response_model=ReminderResponse, tags=["Profiles", "Reminders"])
def get_reminder(
    profile_id: UUID,
    event_id: str,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
):
    """Get reminder for an event"""
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    reminder = run_sql_first(
        text("""
            set search_path=app,public;
            SELECT id, profile_id, event_id, reminder_minutes, notified, created_at, updated_at
            FROM reminders
            WHERE profile_id = :pid AND event_id::text = :eid
        """),
        {"pid": effective_profile_id, "eid": event_id},
    )
    
    if not reminder:
        raise HTTPException(status_code=404, detail="Reminder not found")
    
    return ReminderResponse(
        id=reminder["id"],
        profile_id=reminder["profile_id"],
        event_id=str(reminder["event_id"]),
        reminder_minutes=reminder["reminder_minutes"],
        notified=reminder["notified"],
        created_at=reminder["created_at"],
        updated_at=reminder["updated_at"],
    )


@app.delete("/profiles/{profile_id}/reminders/{event_id}", status_code=200, tags=["Profiles", "Reminders"])
def remove_reminder(
    profile_id: UUID,
    event_id: str,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
):
    """Remove a reminder for an event"""
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    result = run_sql(
        text("""
            set search_path=app,public;
            DELETE FROM reminders
            WHERE profile_id = :pid AND event_id::text = :eid
        """),
        {"pid": effective_profile_id, "eid": event_id},
    )
    
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Reminder not found")
    
    return {"message": "Reminder removed successfully", "profile_id": str(effective_profile_id), "event_id": str(event_id)}


@app.get("/profiles/{profile_id}/reminders", response_model=List[ReminderResponse], tags=["Profiles", "Reminders"])
def get_user_reminders(
    profile_id: UUID,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
):
    """Get all reminders for a user"""
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    # Fetch all data within the transaction to avoid cursor closure issues
    with engine.begin() as conn:
        result = conn.execution_options(stream_results=False).execute(
            text("""
                set search_path=app,public;
                SELECT r.id, r.profile_id, r.event_id, r.reminder_minutes, r.notified, r.created_at, r.updated_at
                FROM reminders r
                JOIN events e ON e.id = r.event_id
                WHERE r.profile_id = :pid
                AND e.start_at > now()
                ORDER BY e.start_at ASC
            """),
            {"pid": effective_profile_id},
        )
        # Fetch all rows while connection is still open
        all_rows = result.fetchall()
        reminders = [dict(row._mapping) for row in all_rows]
    
    return [
        ReminderResponse(
            id=r["id"],
            profile_id=r["profile_id"],
            event_id=str(r["event_id"]),
            reminder_minutes=r["reminder_minutes"],
            notified=r["notified"],
            created_at=r["created_at"],
            updated_at=r["updated_at"],
        )
        for r in reminders
    ]


@app.get("/events/batch", response_model=List[EventOut], tags=["Events"])
def get_events_batch(
    event_ids: str = Query(..., description="Comma-separated list of event IDs"),
):
    """Get multiple events by their IDs (for reminder checking)"""
    try:
        # Parse event IDs
        if not event_ids or not event_ids.strip():
            return []
        
        id_list = [eid.strip() for eid in event_ids.split(',') if eid.strip()]
        if not id_list:
            return []
        
        # Limit to prevent SQL injection and performance issues
        if len(id_list) > 100:
            raise HTTPException(status_code=400, detail="Too many event IDs (max 100)")
        
        # Build query with IN clause
        # Use engine.begin() to ensure proper transaction handling and connection management
        with engine.begin() as conn:
            # Use IN clause with tuple for better compatibility
            # Convert UUID strings to proper format
            placeholders = ','.join([f':id{i}' for i in range(len(id_list))])
            params = {f'id{i}': eid for i, eid in enumerate(id_list)}
            
            try:
                # Fetch all results immediately while connection is open
                result = conn.execution_options(stream_results=False).execute(
                    text(f"""
                        set search_path=app,public;
                        SELECT e.id, e.title, e.description, e.start_at, e.end_at, e.url,
                               c.name AS category, e.venue_name, e.city, e.state,
                               e.provider, e.organizer_name, e.group_type, e.noise_level,
                               e.street, e.postal_code, e.lat, e.lon
                        FROM events e
                        LEFT JOIN categories c ON c.id = e.category_id
                        WHERE e.id::text IN ({placeholders})
                        ORDER BY e.start_at ASC
                    """),
                    params,
                )
                # Fetch all rows immediately to avoid cursor closure issues
                all_rows = result.fetchall()
                # Convert to list of dicts while connection is still open
                result_list = [dict(row._mapping) for row in all_rows]
            except Exception as sql_error:
                logger.error(f"SQL error in get_events_batch: {str(sql_error)}", exc_info=True)
                raise HTTPException(status_code=500, detail=f"Database error: {str(sql_error)}")
            
            events = []
            for r in result_list:
                # Build formatted address if available
                formatted_address = None
                if r.get("street") or r.get("city"):
                    parts = []
                    if r.get("street"):
                        parts.append(r["street"])
                    if r.get("city"):
                        parts.append(r["city"])
                    if r.get("state"):
                        parts.append(r["state"])
                    if r.get("postal_code"):
                        parts.append(r["postal_code"])
                    formatted_address = ", ".join(parts)
                
                events.append(EventOut(
                    id=str(r["id"]),
                    title=r["title"],
                    description=r.get("description"),
                    start_at=r["start_at"],
                    end_at=r.get("end_at"),
                    url=r.get("url"),
                    category=r.get("category"),
                    venue_name=r.get("venue_name"),
                    city=r.get("city"),
                    state=r.get("state"),
                    provider=r.get("provider"),
                    organizer_name=r.get("organizer_name"),
                    distance_mi=None,
                    score=0.0,
                    explanations=None,
                    street=r.get("street"),
                    postal_code=r.get("postal_code"),
                    formatted_address=formatted_address,
                    lat=float(r["lat"]) if r.get("lat") else None,
                    lon=float(r["lon"]) if r.get("lon") else None,
                ))
            
            return events
    except Exception as e:
        logger.error(f"Error fetching events batch: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to fetch events: {str(e)}")


@app.post("/profiles/{profile_id}/reminders/{event_id}/notify", status_code=200, tags=["Profiles", "Reminders"])
def send_reminder_notification(
    profile_id: UUID,
    event_id: str,
    x_profile_id: Optional[str] = Header(None, description="Alternative way to provide profile ID"),
):
    """Send reminder notification (email + mark as notified)"""
    header_profile_id = _validate_profile_id_header(x_profile_id)
    effective_profile_id = header_profile_id if header_profile_id else profile_id
    
    try:
        # Get reminder
        reminder = run_sql_first(
            text("""
                set search_path=app,public;
                SELECT r.id, r.profile_id, r.event_id, r.reminder_minutes, r.notified
                FROM reminders r
                WHERE r.profile_id = :pid AND r.event_id::text = :eid
            """),
            {"pid": effective_profile_id, "eid": event_id},
        )
        
        if not reminder:
            raise HTTPException(status_code=404, detail="Reminder not found")
        
        # Get event details
        event = run_sql_first(
            text("""
                set search_path=app,public;
                SELECT e.id, e.title, e.description, e.start_at, e.end_at, e.url,
                       e.venue_name, e.city, e.state, e.organizer_name
                FROM events e
                WHERE e.id::text = :eid
            """),
            {"eid": event_id},
        )
        
        if not event:
            raise HTTPException(status_code=404, detail="Event not found")
        
        # Get user profile for email
        profile = run_sql_first(
            text("""
                set search_path=app,public;
                SELECT id, email, username, first_name, last_name
                FROM profiles
                WHERE id = :pid
            """),
            {"pid": effective_profile_id},
        )
        
        if not profile:
            raise HTTPException(status_code=404, detail="Profile not found")
        
        # Send email notification
        user_email = profile.get("email")
        email_sent = False
        if user_email:
            try:
                send_reminder_email(
                    to_email=user_email,
                    user_name=profile.get("first_name") or profile.get("username") or "User",
                    event_title=event["title"],
                    event_start=event["start_at"],
                    event_venue=event.get("venue_name") or event.get("city") or "TBD",
                    event_url=event.get("url"),
                    reminder_minutes=reminder["reminder_minutes"],
                )
                email_sent = True
                logger.info(f"Reminder email sent to {user_email} for event {event_id}")
            except Exception as email_error:
                logger.error(f"Failed to send reminder email: {str(email_error)}", exc_info=True)
                # Don't fail the request if email fails, still mark as notified
        
        # Mark reminder as notified
        run_sql(
            text("""
                set search_path=app,public;
                UPDATE reminders
                SET notified = true, updated_at = now()
                WHERE id = :rid
            """),
            {"rid": reminder["id"]},
        )
        
        return {
            "message": "Reminder notification sent",
            "email_sent": email_sent,
            "profile_id": str(effective_profile_id),
            "event_id": event_id,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error sending reminder notification: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to send reminder notification: {str(e)}")


def send_reminder_email(
    to_email: str,
    user_name: str,
    event_title: str,
    event_start: datetime,
    event_venue: str,
    event_url: Optional[str],
    reminder_minutes: int,
):
    """Send reminder email using SMTP"""
    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
    
    # Get email configuration from environment
    smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER")
    smtp_password = os.getenv("SMTP_PASSWORD")
    smtp_from = os.getenv("SMTP_FROM", smtp_user)
    
    if not smtp_user or not smtp_password:
        logger.warning("SMTP not configured, skipping email send")
        return
    
    # Format event start time
    if event_start.tzinfo is None:
        event_start = event_start.replace(tzinfo=timezone.utc)
    event_time_str = event_start.strftime("%A, %B %d, %Y at %I:%M %p")
    
    # Format reminder time
    if reminder_minutes < 60:
        reminder_str = f"{reminder_minutes} minutes"
    else:
        hours = reminder_minutes // 60
        reminder_str = f"{hours} hour{'s' if hours > 1 else ''}"
    
    # Create email
    msg = MIMEMultipart('alternative')
    msg['Subject'] = f"🔔 Event Reminder: {event_title}"
    msg['From'] = smtp_from
    msg['To'] = to_email
    
    # Email body
    text_content = f"""
Hi {user_name},

This is a reminder that "{event_title}" starts in {reminder_str}.

Event Details:
- Title: {event_title}
- Start Time: {event_time_str}
- Location: {event_venue}
"""
    if event_url:
        text_content += f"- More Info: {event_url}\n"
    
    text_content += "\nDon't miss out!\n\n- Baltimore Buzz"
    
    html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background-color: #FFD700; padding: 20px; text-align: center; border-radius: 5px 5px 0 0; }}
        .content {{ background-color: #f9f9f9; padding: 20px; border-radius: 0 0 5px 5px; }}
        .event-title {{ font-size: 24px; font-weight: bold; color: #2c3e50; margin: 20px 0; }}
        .event-details {{ background-color: white; padding: 15px; border-radius: 5px; margin: 15px 0; }}
        .event-detail {{ margin: 10px 0; }}
        .button {{ display: inline-block; padding: 12px 24px; background-color: #FFD700; color: #333; text-decoration: none; border-radius: 5px; font-weight: bold; margin-top: 15px; }}
        .footer {{ text-align: center; margin-top: 20px; color: #666; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔔 Event Reminder</h1>
        </div>
        <div class="content">
            <p>Hi {user_name},</p>
            <p>This is a reminder that <strong>"{event_title}"</strong> starts in <strong>{reminder_str}</strong>.</p>
            
            <div class="event-details">
                <div class="event-title">{event_title}</div>
                <div class="event-detail"><strong>Start Time:</strong> {event_time_str}</div>
                <div class="event-detail"><strong>Location:</strong> {event_venue}</div>
"""
    if event_url:
        html_content += f'                <div class="event-detail"><a href="{event_url}" class="button">View Event Details</a></div>'
    
    html_content += """
            </div>
            
            <p>Don't miss out!</p>
        </div>
        <div class="footer">
            <p>Baltimore Buzz - Discover Amazing Events</p>
        </div>
    </div>
</body>
</html>
"""
    
    # Attach parts
    msg.attach(MIMEText(text_content, 'plain'))
    msg.attach(MIMEText(html_content, 'html'))
    
    # Send email
    try:
        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_password)
            server.send_message(msg)
        logger.info(f"Reminder email sent successfully to {to_email}")
    except Exception as e:
        logger.error(f"Failed to send email: {str(e)}", exc_info=True)
        raise


class FeedbackCreate(BaseModel):
    """Request body for creating/updating feedback"""
    profile_id: UUID = Field(..., description="Profile ID")
    event_id: str = Field(..., description="Event ID")
    rating: int = Field(..., ge=1, le=5, description="Rating from 1 to 5 stars")
    review_text: Optional[str] = Field(None, max_length=1000, description="Optional review text")
    would_recommend: Optional[bool] = Field(None, description="Whether user would recommend this event")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "profile_id": "123e4567-e89b-12d3-a456-426614174000",
                    "event_id": "123e4567-e89b-12d3-a456-426614174001",
                    "rating": 4,
                    "review_text": "Great event, would recommend!",
                    "would_recommend": True
                }
            ]
        }
    }


class FeedbackResponse(BaseModel):
    """Response for feedback creation/update"""
    id: UUID
    profile_id: UUID
    event_id: str
    rating: int
    review_text: Optional[str] = None
    would_recommend: Optional[bool] = None
    created_at: datetime
    updated_at: datetime

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "id": "123e4567-e89b-12d3-a456-426614174002",
                    "profile_id": "123e4567-e89b-12d3-a456-426614174000",
                    "event_id": "123e4567-e89b-12d3-a456-426614174001",
                    "rating": 4,
                    "review_text": "Great event, would recommend!",
                    "would_recommend": True,
                    "created_at": "2024-01-15T10:30:00Z",
                    "updated_at": "2024-01-15T10:30:00Z"
                }
            ]
        }
    }


class FeedbackItem(BaseModel):
    """Individual feedback item for GET response"""
    id: UUID
    event_id: str
    event_title: str
    rating: int
    review_text: Optional[str] = None
    would_recommend: Optional[bool] = None
    created_at: datetime
    updated_at: datetime

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "id": "123e4567-e89b-12d3-a456-426614174002",
                    "event_id": "123e4567-e89b-12d3-a456-426614174001",
                    "event_title": "Baltimore Music Festival",
                    "rating": 4,
                    "review_text": "Great event, would recommend!",
                    "would_recommend": True,
                    "created_at": "2024-01-15T10:30:00Z",
                    "updated_at": "2024-01-15T10:30:00Z"
                }
            ]
        }
    }


class FeedbackListResponse(BaseModel):
    """Response containing list of feedback items"""
    items: List[FeedbackItem]
    total: int

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "items": [
                        {
                            "id": "123e4567-e89b-12d3-a456-426614174002",
                            "event_id": "123e4567-e89b-12d3-a456-426614174001",
                            "event_title": "Baltimore Music Festival",
                            "rating": 4,
                            "comment": "Great event, would recommend!",
                            "created_at": "2024-01-15T10:30:00Z",
                            "updated_at": "2024-01-15T10:30:00Z"
                        }
                    ],
                    "total": 1
                }
            ]
        }
    }


# === Deduplication & Provenance Models ===
class EventAliasItem(BaseModel):
    """Provenance record for an event from a specific source"""
    source: str
    source_event_id: str
    created_at: datetime


class EventProvenanceResponse(BaseModel):
    """Response containing event provenance and aliases"""
    event_id: str
    canonical_event_id: Optional[str] = None
    fetched_at: Optional[datetime] = None
    last_seen: Optional[datetime] = None
    source: Optional[str] = None
    source_event_id: Optional[str] = None
    aliases: List[EventAliasItem] = []


class IntegrityCheckItem(BaseModel):
    """Single integrity check result"""
    check_name: str
    passed: bool
    issues: Optional[List[Dict[str, Any]]] = None
    violations: Optional[List[Dict[str, Any]]] = None


class IntegrityCheckResponse(BaseModel):
    """Response containing all integrity check results"""
    all_passed: bool
    checks: List[IntegrityCheckItem]
    timestamp: Optional[datetime] = None


@app.post("/feedback", response_model=FeedbackResponse, status_code=200, tags=["Feedback"])
def create_or_update_feedback(feedback_data: FeedbackCreate):
    """
    Create or update feedback for an event.
    
    Upserts feedback with validation of rating range and unique constraint.
    Triggers learning updates for user preferences and bandit algorithm.
    """
    try:
        # Convert profile_id to UUID if necessary (Pydantic already validates, but keep defensive)
        raw_profile_id = feedback_data.profile_id
        try:
            if isinstance(feedback_data.profile_id, str):
                profile_uuid = UUID(feedback_data.profile_id)
            else:
                profile_uuid = feedback_data.profile_id
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid profile ID format: {feedback_data.profile_id}")
        
        with engine.begin() as conn:
            # Verify profile exists
            profile_check = conn.execute(
                text("set search_path=app,public; SELECT 1 FROM profiles WHERE id = :pid"),
                {"pid": profile_uuid},
            ).fetchone()
            if not profile_check:
                logger.warning(f"Profile {profile_uuid} not found")
                raise HTTPException(status_code=404, detail=f"Profile {feedback_data.profile_id} not found")

            # Verify event exists
            event_check = conn.execute(
                text("set search_path=app,public; SELECT 1 FROM events WHERE id::text = :eid"),
                {"eid": feedback_data.event_id},
            ).fetchone()
            if not event_check:
                logger.warning(f"Event {feedback_data.event_id} not found")
                raise HTTPException(status_code=404, detail=f"Event {feedback_data.event_id} not found")

            # Upsert feedback
            logger.info(f"Upserting feedback...")
            result = conn.execute(
                text("""
                    set search_path=app,public;
                    INSERT INTO feedback (id, profile_id, event_id, rating, review_text, would_recommend, created_at, updated_at)
                    SELECT gen_random_uuid(), :pid, e.id, :rating, :review_text, :would_recommend, now(), now()
                    FROM events e WHERE e.id::text = :eid
                    ON CONFLICT (profile_id, event_id)
                    DO UPDATE SET 
                        rating = EXCLUDED.rating,
                        review_text = EXCLUDED.review_text,
                        would_recommend = EXCLUDED.would_recommend,
                        updated_at = now()
                    RETURNING id, profile_id, event_id, rating, review_text, would_recommend, created_at, updated_at
                """),
                {
                    "pid": profile_uuid,
                    "eid": feedback_data.event_id,
                    "rating": feedback_data.rating,
                    "review_text": feedback_data.review_text,
                    "would_recommend": feedback_data.would_recommend,
                },
            ).fetchone()
            logger.info(f"Upsert result: {result}")

            if not result:
                raise HTTPException(status_code=500, detail="Failed to create/update feedback")

        # Trigger learning updates (log errors but don't fail the request)
        try:
            process_feedback_learning(
                profile_id=profile_uuid,
                event_id=feedback_data.event_id,
                rating=feedback_data.rating
            )
        except Exception as e:
            # Log the error with full traceback but don't fail the feedback submission
            import traceback
            logger.error(f"Learning update failed for profile {profile_uuid}, event {feedback_data.event_id}: {e}\n{traceback.format_exc()}")

        return FeedbackResponse(
            id=result[0],
            profile_id=result[1],
            event_id=str(result[2]),
            rating=result[3],
            review_text=result[4],
            would_recommend=result[5],
            created_at=result[6],
            updated_at=result[7],
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process feedback: {str(e)}")


@app.get("/feedback", response_model=FeedbackListResponse, tags=["Feedback"])
def get_feedback(
    profile_id: UUID = Query(..., description="Profile ID to get feedback for"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of items to return"),
):
    """
    Get recent feedback ratings for a profile.
    
    Returns feedback items sorted by newest first, including event details.
    Used for QA/UI display of user's feedback history.
    """
    try:
        # Use a single connection for all queries to avoid pool exhaustion
        with engine.connect() as conn:
            # Verify profile exists
            profile_check = conn.execute(
                text("set search_path=app,public; SELECT 1 FROM profiles WHERE id = :pid"),
                {"pid": profile_id},
            ).fetchone()
            if not profile_check:
                raise HTTPException(status_code=404, detail=f"Profile {profile_id} not found")

            # Get feedback with event titles, sorted by newest first - fetch and convert to dicts immediately
            result = conn.execute(
                text("""
                    set search_path=app,public;
                    SELECT f.id, f.event_id, e.title as event_title, f.rating, f.review_text, 
                           f.would_recommend, f.created_at, f.updated_at
                    FROM feedback f
                    JOIN events e ON e.id = f.event_id
                    WHERE f.profile_id = :pid
                    ORDER BY f.created_at DESC
                    LIMIT :limit
                """),
                {"pid": profile_id, "limit": limit},
            )
            all_rows = result.fetchall()
            rows = [dict(row._mapping) for row in all_rows]

            # Get total count for this profile
            total_count = conn.execute(
                text("set search_path=app,public; SELECT COUNT(*) FROM feedback WHERE profile_id = :pid"),
                {"pid": profile_id},
            ).scalar_one()

        items = [
            FeedbackItem(
                id=r["id"],
                event_id=str(r["event_id"]),
                event_title=r["event_title"],
                rating=r["rating"],
                review_text=r["review_text"],
                would_recommend=r["would_recommend"],
                created_at=r["created_at"],
                updated_at=r["updated_at"],
            )
            for r in rows
        ]

        return FeedbackListResponse(items=items, total=total_count)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get feedback: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to get feedback: {str(e)}")


# === Deduplication & Provenance Endpoints ===
@app.get("/events/{event_id}/provenance", response_model=EventProvenanceResponse, tags=["Provenance"])
def get_event_provenance(event_id: str):
    """
    Get provenance information for an event (B3).
    
    Returns:
    - Canonical event ID if this is a duplicate
    - Source and external ID (provider provenance)
    - Fetched and last seen timestamps
    - All aliases (source history) for this event
    """
    try:
        # Get event base provenance
        result = run_sql_first(
            text("""
                set search_path=app,public;
                select id, canonical_event_id, provider, external_id, fetched_at, last_seen
                from events
                where id = :event_id
            """),
            {"event_id": str(event_id)}
        )
        
        if not result:
            raise HTTPException(status_code=404, detail=f"Event {event_id} not found")
        
        # Get canonical ID (may be self)
        canonical_id = get_canonical_event(event_id)
        
        # Get aliases if this is a canonical event
        aliases = []
        if canonical_id and canonical_id == event_id:
            alias_data = get_event_aliases(canonical_id)
            aliases = [
                EventAliasItem(
                    source=a["source"],
                    source_event_id=a["source_event_id"],
                    created_at=a["created_at"]
                )
                for a in alias_data
            ]
        
        return EventProvenanceResponse(
            event_id=str(event_id),
            canonical_event_id=str(result["canonical_event_id"]) if result["canonical_event_id"] else None,
            fetched_at=result["fetched_at"],
            last_seen=result["last_seen"],
            source=result["provider"],
            source_event_id=result["external_id"],
            aliases=aliases
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get event provenance: {str(e)}")


@app.get("/admin/integrity", response_model=IntegrityCheckResponse, tags=["Admin"])
def run_integrity_checks():
    """
    Run all integrity checks on deduplication data (B4).
    
    Checks:
    - No circular aliases
    - No orphaned canonical references
    - Uniqueness of (source, source_event_id) in aliases
    - All alias canonical refs point to existing events
    - No event is its own canonical
    
    Returns aggregated results with pass/fail status.
    """
    try:
        results = run_all_checks()
        
        check_items = [
            IntegrityCheckItem(
                check_name=check.get("check_name", "unknown"),
                passed=check.get("passed", False),
                issues=check.get("issues"),
                violations=check.get("violations")
            )
            for check in results.get("checks", [])
        ]
        
        return IntegrityCheckResponse(
            all_passed=results.get("all_passed", False),
            checks=check_items,
            timestamp=datetime.now(timezone.utc)
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to run integrity checks: {str(e)}")


@app.post("/admin/sync-geom", tags=["Admin"])
def sync_geom_endpoint():
    """
    [C2] Sync the geom column for all events with lat/lon but missing geom.
    
    This is useful for:
    - Backfilling after running the PostGIS migration
    - Fixing any events where geom got out of sync
    
    Returns:
        Number of events updated
    """
    try:
        updated_count = sync_event_geom()
        logger.info(f"Synced geom column for {updated_count} events")
        return {
            "success": True,
            "updated_count": updated_count,
            "message": f"Successfully synced geom for {updated_count} events"
        }
    except Exception as e:
        logger.error(f"Failed to sync geom: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to sync geom: {str(e)}")


@app.get("/dev/explain", tags=["Development"])
def explain_query(sql: str = Query(..., description="SELECT query to explain (read-only)")):
    """
    [C5] Development helper: EXPLAIN ANALYZE a SELECT query.
    
    Returns the query execution plan with timing and buffer statistics.
    Only accepts SELECT queries for safety.
    
    **WARNING**: This endpoint should be disabled in production or protected with auth.
    """
    try:
        # Safety check: only allow SELECT queries
        sql_lower = sql.strip().lower()
        if not sql_lower.startswith("select"):
            raise HTTPException(
                status_code=400,
                detail="Only SELECT queries are allowed. This is a read-only analysis tool."
            )
        
        # Run EXPLAIN ANALYZE
        explain_sql = text(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {sql}")
        result = run_sql(explain_sql)
        plan = result.fetchone()[0]
        
        return {
            "query": sql,
            "plan": plan[0] if isinstance(plan, list) else plan,
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"EXPLAIN query failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to explain query: {str(e)}")


# ========================================
# OAUTH AUTHENTICATION ENDPOINTS
# ========================================

async def verify_clerk_token(token: str) -> Dict[str, Any]:
    """
    Verify Clerk JWT token and return user info.
    Decodes the JWT to get user ID, then fetches user details from Clerk API.
    """
    try:
        clerk_secret_key = os.getenv("CLERK_SECRET_KEY")
        
        if not clerk_secret_key:
            raise HTTPException(status_code=500, detail="Clerk secret key not configured")
        
        # Decode JWT to get user ID
        import base64
        import json
        
        try:
            # Decode JWT (format: header.payload.signature)
            parts = token.split('.')
            if len(parts) != 3:
                raise HTTPException(status_code=401, detail="Invalid Clerk token format")
            
            # Decode payload (base64url)
            payload = parts[1]
            # Add padding if needed
            padding = len(payload) % 4
            if padding:
                payload += '=' * (4 - padding)
            
            decoded_payload = base64.urlsafe_b64decode(payload)
            token_data = json.loads(decoded_payload)
            
            user_id = token_data.get("sub") or token_data.get("userId")
            
            if not user_id:
                raise HTTPException(status_code=401, detail="Invalid Clerk token: missing user ID")
            
            # Fetch user details from Clerk API
            async with httpx.AsyncClient() as client:
                user_response = await client.get(
                    f"https://api.clerk.com/v1/users/{user_id}",
                    headers={
                        "Authorization": f"Bearer {clerk_secret_key}",
                    },
                    timeout=10.0
                )
                user_response.raise_for_status()
                user_data = user_response.json()
                
                # Extract email (primary email address)
                primary_email = None
                if user_data.get("email_addresses"):
                    for email_obj in user_data["email_addresses"]:
                        if email_obj.get("id") == user_data.get("primary_email_address_id"):
                            primary_email = email_obj.get("email_address")
                            break
                    if not primary_email and user_data["email_addresses"]:
                        primary_email = user_data["email_addresses"][0].get("email_address")
                
                if not primary_email:
                    raise HTTPException(status_code=401, detail="No email address found for Clerk user")
                
                # Extract name
                first_name = user_data.get("first_name")
                last_name = user_data.get("last_name")
                username = user_data.get("username")
                
                # Extract image URL
                image_url = user_data.get("image_url")
                
                return {
                    "provider_id": user_id,
                    "email": primary_email,
                    "email_verified": True,  # Clerk verifies emails
                    "name": f"{first_name or ''} {last_name or ''}".strip() or username or primary_email.split('@')[0],
                    "given_name": first_name,
                    "family_name": last_name,
                    "picture": image_url,
                    "username": username,
                }
        except (json.JSONDecodeError, ValueError, KeyError) as e:
            logger.error(f"Error decoding Clerk token: {str(e)}")
            raise HTTPException(status_code=401, detail="Invalid Clerk token format")
                
    except HTTPException:
        raise
    except httpx.HTTPError as e:
        logger.error(f"Clerk token verification failed: {str(e)}")
        raise HTTPException(status_code=401, detail="Failed to verify Clerk token")
    except Exception as e:
        logger.error(f"Clerk token verification error: {str(e)}")
        raise HTTPException(status_code=500, detail="Error verifying Clerk token")


async def verify_firebase_token(token: str) -> Dict[str, Any]:
    """
    Verify Firebase ID token and return user info.
    Uses Firebase's token verification endpoint for email/password and OAuth tokens.
    """
    try:
        firebase_project_id = os.getenv("FIREBASE_PROJECT_ID", "fall25oose-team-jay")
        firebase_api_key = os.getenv("FIREBASE_API_KEY", "AIzaSyDfj1kCwX4YMEaROEV3XssAAdAYbPz90eg")
        
        # Log configuration status (without exposing sensitive data)
        if not firebase_api_key or firebase_api_key == "AIzaSyDfj1kCwX4YMEaROEV3XssAAdAYbPz90eg":
            logger.warning("Using default Firebase API key - ensure FIREBASE_API_KEY is set in production")
        if not firebase_project_id:
            logger.error("FIREBASE_PROJECT_ID is not set")
            raise HTTPException(status_code=500, detail="Firebase configuration error: FIREBASE_PROJECT_ID not set")
        
        async with httpx.AsyncClient() as client:
            # Try Firebase's token verification endpoint first
            # This works for both email/password and OAuth tokens
            try:
                response = await client.post(
                    f"https://identitytoolkit.googleapis.com/v1/accounts:lookup",
                    params={"key": firebase_api_key},
                    json={"idToken": token},
                    timeout=10.0
                )
                response.raise_for_status()
                data = response.json()
                
                if "error" in data:
                    raise HTTPException(status_code=401, detail=f"Invalid Firebase token: {data.get('error', {}).get('message', 'Unknown error')}")
                
                if "users" not in data or len(data["users"]) == 0:
                    raise HTTPException(status_code=401, detail="No user found for Firebase token")
                
                user_data = data["users"][0]
                
                # Extract user info
                email = user_data.get("email")
                provider_id = user_data.get("localId") or user_data.get("uid")
                
                if not email or not provider_id:
                    raise HTTPException(status_code=401, detail="Invalid Firebase token: missing email or user ID")
                
                # Parse name if available
                display_name = user_data.get("displayName", "")
                name_parts = display_name.split(" ", 1) if display_name else []
                given_name = name_parts[0] if name_parts else None
                family_name = name_parts[1] if len(name_parts) > 1 else None
                
                return {
                    "provider_id": provider_id,
                    "email": email,
                    "email_verified": user_data.get("emailVerified", False),
                    "name": display_name,
                    "given_name": given_name,
                    "family_name": family_name,
                    "picture": user_data.get("photoUrl"),
                }
            except httpx.HTTPStatusError as e:
                # If Firebase endpoint fails, fall back to Google's tokeninfo endpoint
                # This works for Firebase OAuth tokens (Google Sign-In via Firebase)
                logger.warning(f"Firebase token verification failed, trying Google tokeninfo: {str(e)}")
                response = await client.get(
                    "https://oauth2.googleapis.com/tokeninfo",
                    params={"id_token": token},
                    timeout=10.0
                )
                response.raise_for_status()
                data = response.json()
                
                if "error" in data:
                    raise HTTPException(status_code=401, detail=f"Invalid token: {data.get('error')}")
                
                # Verify audience matches Firebase project ID
                token_audience = data.get("aud")
                if firebase_project_id and token_audience != firebase_project_id:
                    logger.warning(f"Token audience mismatch: {token_audience} (expected {firebase_project_id})")
                
                return {
                    "provider_id": data["sub"],
                    "email": data.get("email"),
                    "email_verified": data.get("email_verified", False),
                    "name": data.get("name", ""),
                    "given_name": data.get("given_name"),
                    "family_name": data.get("family_name"),
                    "picture": data.get("picture"),
                }
    except HTTPException:
        raise
    except httpx.HTTPStatusError as e:
        # Log detailed error information for debugging
        error_detail = f"HTTP {e.response.status_code}"
        try:
            error_body = e.response.json()
            error_detail += f": {error_body.get('error', {}).get('message', str(e))}"
        except:
            error_detail += f": {str(e)}"
        logger.error(f"Firebase token verification HTTP error: {error_detail}")
        raise HTTPException(status_code=401, detail=f"Failed to verify Firebase token: {error_detail}")
    except httpx.RequestError as e:
        # Network/connection errors
        logger.error(f"Firebase token verification network error: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail="Network error connecting to Firebase. Please check your deployment's network configuration."
        )
    except httpx.HTTPError as e:
        logger.error(f"Firebase token verification failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=401, detail="Failed to verify Firebase token")
    except Exception as e:
        logger.error(f"Firebase token verification error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500, 
            detail=f"Error verifying Firebase token: {type(e).__name__}: {str(e)}"
        )


async def verify_google_token(token: str) -> Dict[str, Any]:
    """
    Verify Google ID token and return user info.
    For direct Google OAuth tokens (not Firebase).
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://oauth2.googleapis.com/tokeninfo",
                params={"id_token": token},
                timeout=10.0
            )
            response.raise_for_status()
            data = response.json()
            
            # Verify token is valid
            if "error" in data:
                raise HTTPException(status_code=401, detail=f"Invalid Google token: {data.get('error')}")
            
            # Verify audience matches Google Client ID
            google_client_id = os.getenv("GOOGLE_CLIENT_ID")
            token_audience = data.get("aud")
            
            if google_client_id and token_audience != google_client_id:
                logger.warning(f"Token audience mismatch: {token_audience} (expected {google_client_id})")
            
            return {
                "provider_id": data["sub"],
                "email": data.get("email"),
                "email_verified": data.get("email_verified", False),
                "name": data.get("name", ""),
                "given_name": data.get("given_name"),
                "family_name": data.get("family_name"),
                "picture": data.get("picture"),
            }
    except httpx.HTTPError as e:
        logger.error(f"Google token verification failed: {str(e)}")
        raise HTTPException(status_code=401, detail="Failed to verify Google token")
    except Exception as e:
        logger.error(f"Google token verification error: {str(e)}")
        raise HTTPException(status_code=500, detail="Error verifying Google token")


async def verify_facebook_token(token: str) -> Dict[str, Any]:
    """
    Verify Facebook access token and return user info.
    Uses Facebook Graph API for verification.
    """
    try:
        app_id = os.getenv("FACEBOOK_APP_ID")
        app_secret = os.getenv("FACEBOOK_APP_SECRET")
        
        if not app_id or not app_secret:
            raise HTTPException(status_code=500, detail="Facebook OAuth not configured")
        
        async with httpx.AsyncClient() as client:
            # First verify the token
            verify_response = await client.get(
                "https://graph.facebook.com/debug_token",
                params={
                    "input_token": token,
                    "access_token": f"{app_id}|{app_secret}"
                },
                timeout=10.0
            )
            verify_response.raise_for_status()
            verify_data = verify_response.json()
            
            if "error" in verify_data or not verify_data.get("data", {}).get("is_valid"):
                raise HTTPException(status_code=401, detail="Invalid Facebook token")
            
            # Get user info
            user_response = await client.get(
                "https://graph.facebook.com/me",
                params={
                    "access_token": token,
                    "fields": "id,name,email,picture"
                },
                timeout=10.0
            )
            user_response.raise_for_status()
            user_data = user_response.json()
            
            # Parse name
            name_parts = user_data.get("name", "").split(" ", 1)
            given_name = name_parts[0] if name_parts else None
            family_name = name_parts[1] if len(name_parts) > 1 else None
            
            return {
                "provider_id": user_data["id"],
                "email": user_data.get("email"),
                "email_verified": True,  # Facebook emails are verified
                "name": user_data.get("name", ""),
                "given_name": given_name,
                "family_name": family_name,
                "picture": user_data.get("picture", {}).get("data", {}).get("url") if user_data.get("picture") else None,
            }
    except httpx.HTTPError as e:
        logger.error(f"Facebook token verification failed: {str(e)}")
        raise HTTPException(status_code=401, detail="Failed to verify Facebook token")
    except Exception as e:
        logger.error(f"Facebook token verification error: {str(e)}")
        raise HTTPException(status_code=500, detail="Error verifying Facebook token")


async def verify_apple_token(token: str) -> Dict[str, Any]:
    """
    Verify Apple ID token and return user info.
    Note: Apple Sign-In requires JWT verification. This is a simplified version.
    For production, use proper JWT verification with Apple's public keys.
    """
    try:
        # Apple tokens are JWTs. For a proper implementation, you should:
        # 1. Decode the JWT (without verification first)
        # 2. Get Apple's public keys from https://appleid.apple.com/auth/keys
        # 3. Verify the JWT signature
        # 4. Verify the token claims (iss, aud, exp, etc.)
        
        # For now, we'll use a simplified approach with Apple's tokeninfo endpoint
        # Note: Apple doesn't provide a tokeninfo endpoint like Google, so this is a placeholder
        # In production, implement proper JWT verification
        
        import base64
        
        # Decode JWT payload (without verification - for demo only)
        parts = token.split(".")
        if len(parts) != 3:
            raise HTTPException(status_code=401, detail="Invalid Apple token format")
        
        # Decode payload
        payload = json.loads(base64.urlsafe_b64decode(parts[1] + "=="))
        
        # Basic validation
        if payload.get("iss") != "https://appleid.apple.com":
            raise HTTPException(status_code=401, detail="Invalid Apple token issuer")
        
        return {
            "provider_id": payload.get("sub"),
            "email": payload.get("email"),
            "email_verified": payload.get("email_verified", False),
            "name": payload.get("name", {}).get("fullName") if payload.get("name") else "",
            "given_name": payload.get("name", {}).get("firstName") if payload.get("name") else None,
            "family_name": payload.get("name", {}).get("lastName") if payload.get("name") else None,
            "picture": None,  # Apple doesn't provide profile pictures
        }
    except Exception as e:
        logger.error(f"Apple token verification error: {str(e)}")
        raise HTTPException(status_code=401, detail="Failed to verify Apple token")


class FirebaseAuthRequest(BaseModel):
    """Request body for Firebase authentication with optional username"""
    token: str = Field(..., description="Firebase ID token")
    username: Optional[str] = Field(None, max_length=50, description="Optional username for new accounts")


class ClerkAuthRequest(BaseModel):
    """Request body for Clerk authentication with optional username"""
    token: str = Field(..., description="Clerk JWT token")
    username: Optional[str] = Field(None, max_length=50, description="Optional username for new accounts")


@app.post("/auth/firebase", response_model=OAuthAuthResponse, tags=["Authentication"])
async def authenticate_firebase(request: FirebaseAuthRequest):
    """
    Authenticate user with Firebase (email/password or OAuth).
    
    Verifies the Firebase ID token and creates/links a user profile.
    Supports optional username parameter for new account creation.
    """
    try:
        # Verify Firebase ID token using Firebase's verification endpoint
        # This properly handles email/password tokens and OAuth tokens
        user_info = await verify_firebase_token(request.token)
        
        # For Firebase email/password, email is always verified
        email = user_info["email"]
        provider_id = user_info["provider_id"]  # Firebase UID
        
        # Determine provider type based on token issuer
        # Firebase email/password tokens have issuer: https://securetoken.google.com/{project_id}
        # Firebase OAuth tokens have issuer: https://accounts.google.com
        # For now, we'll use 'firebase' as provider for email/password
        provider = "firebase"  # Default for email/password
        
        # Check if profile exists with this Firebase UID or email
        existing_profile = run_sql_first(
            text("""
                SET search_path = app, public;
                SELECT id, username, email, first_name, last_name, avatar_url, provider, provider_id
                FROM profiles
                WHERE provider_id = :provider_id OR email = :email
                ORDER BY CASE WHEN provider_id = :provider_id THEN 0 ELSE 1 END
                LIMIT 1
            """),
            {"provider_id": provider_id, "email": email}
        )
        
        if existing_profile:
            # Update provider_id if not set
            if not existing_profile.get("provider_id"):
                run_sql(
                    text("""
                        SET search_path = app, public;
                        UPDATE profiles
                        SET provider = :provider, provider_id = :provider_id,
                            updated_at = NOW()
                        WHERE id = :id
                    """),
                    {
                        "id": existing_profile["id"],
                        "provider": provider,
                        "provider_id": provider_id
                    }
                )
            
            # Update username if provided and different
            if request.username and request.username != existing_profile.get("username"):
                # Check if new username is available
                username_check = run_sql_first(
                    text("SELECT id FROM profiles WHERE username = :username AND id != :id"),
                    {"username": request.username, "id": existing_profile["id"]}
                )
                
                if not username_check:
                    run_sql(
                        text("""
                            SET search_path = app, public;
                            UPDATE profiles
                            SET username = :username, updated_at = NOW()
                            WHERE id = :id
                        """),
                        {"id": existing_profile["id"], "username": request.username}
                    )
                    # Reload profile to get updated username
                    existing_profile = run_sql_first(
                        text("""
                            SET search_path = app, public;
                            SELECT id, username, email, first_name, last_name, avatar_url
                            FROM profiles WHERE id = :id
                        """),
                        {"id": existing_profile["id"]}
                    )
            
            return OAuthAuthResponse(
                profile_id=existing_profile["id"],
                username=existing_profile["username"],
                email=existing_profile["email"],
                first_name=existing_profile.get("first_name"),
                last_name=existing_profile.get("last_name"),
                avatar_url=existing_profile.get("avatar_url"),
                is_new_user=False
            )
        
        # New user - create profile
        profile_id = uuid4()
        
        # Use provided username or generate from email
        if request.username:
            username = request.username
            # Ensure username is unique
            counter = 1
            username_base = username
            while run_sql_first(
                text("SELECT id FROM profiles WHERE username = :username"),
                {"username": username}
            ):
                username = f"{username_base}{counter}"
                counter += 1
        else:
            # Generate username from email
            username_base = email.split('@')[0].replace('.', '_').replace('-', '_')[:50]
            username = username_base
            # Ensure username is unique
            counter = 1
            while run_sql(
                text("SELECT id FROM profiles WHERE username = :username"),
                {"username": username}
            ).mappings().first():
                username = f"{username_base}{counter}"
                counter += 1
        
        # Create profile
        run_sql(
            text("""
                SET search_path = app, public;
                INSERT INTO profiles (id, user_id, username, email, provider, provider_id, 
                                    first_name, last_name, avatar_url, created_at, updated_at)
                VALUES (:id, :user_id, :username, :email, :provider, :provider_id,
                        :first_name, :last_name, :avatar_url, NOW(), NOW())
            """),
            {
                "id": profile_id,
                "user_id": str(uuid4()),
                "username": username,
                "email": email,
                "provider": provider,
                "provider_id": provider_id,
                "first_name": user_info.get("given_name"),
                "last_name": user_info.get("family_name"),
                "avatar_url": user_info.get("picture")
            }
        )
        
        # Initialize bandit state
        try:
            dim = feature_dim()
            identity_matrix = [[1.0 if i == j else 0.0 for j in range(dim)] for i in range(dim)]
            zero_vector = [0.0] * dim
            
            run_sql(
                text("""
                    set search_path=app,public;
                    INSERT INTO bandit_state (profile_id, dim, A, B, updated_at)
                    VALUES (:profile_id, :dim, :a, :b, now())
                    ON CONFLICT (profile_id) DO NOTHING
                """),
                {"profile_id": profile_id, "dim": dim, "a": json.dumps(identity_matrix), "b": json.dumps(zero_vector)},
            )
        except Exception as e:
            # Log but don't fail authentication if bandit state initialization fails
            logger.warning(f"Failed to initialize bandit state for profile {profile_id}: {str(e)}")
        
        return OAuthAuthResponse(
            profile_id=profile_id,
            username=username,
            email=email,
            first_name=user_info.get("given_name"),
            last_name=user_info.get("family_name"),
            avatar_url=user_info.get("picture"),
            is_new_user=True
        )
    except HTTPException:
        # Re-raise HTTP exceptions (like 401 from verify_firebase_token)
        raise
    except Exception as e:
        # Log full traceback for debugging
        logger.error(f"Firebase authentication error: {str(e)}", exc_info=True)
        # Include more context in error message
        error_detail = str(e)
        if hasattr(e, '__class__'):
            error_detail = f"{e.__class__.__name__}: {error_detail}"
        
        # Provide more helpful error messages based on error type
        # Check database errors FIRST (before generic connection errors) since they contain "connection" in the message
        error_str_lower = str(e).lower()
        error_type = type(e).__name__.lower()
        
        # Database-specific errors (check first to avoid misclassification)
        if "tenant or user not found" in error_str_lower or ("operationalerror" in error_type and "tenant" in error_str_lower):
            error_message = (
                f"Database connection failed: {error_detail}. "
                "For Supabase Transaction mode (port 6543), the username must be in format 'postgres.[project-ref]'. "
                "Please copy the connection string directly from Supabase Dashboard → Settings → Database → Transaction mode. "
                "See SUPABASE_CONNECTION_FIX.md for detailed instructions."
            )
        elif "operationalerror" in error_type or "database" in error_str_lower or "sql" in error_str_lower or "psycopg2" in error_str_lower:
            if "maxclients" in error_str_lower:
                error_message = (
                    f"Database connection pool exhausted: {error_detail}. "
                    "Consider switching to Supabase Transaction mode (port 6543) for better connection limits. "
                    "See SUPABASE_CONNECTION_FIX.md for instructions."
                )
            elif "connection" in error_str_lower and ("pooler.supabase.com" in str(e) or "supabase" in error_str_lower):
                error_message = (
                    f"Database connection failed: {error_detail}. "
                    "Please verify your DATABASE_URL is correctly set. For Supabase, ensure you're using the Transaction mode connection string from the dashboard. "
                    "See SUPABASE_CONNECTION_FIX.md for instructions."
                )
            else:
                error_message = f"Database error during authentication: {error_detail}. Please check your DATABASE_URL configuration."
        # Firebase-specific errors
        elif "verify_firebase_token" in str(e) or "token verification" in error_str_lower:
            error_message = f"Firebase token verification failed: {error_detail}. Please check FIREBASE_PROJECT_ID and FIREBASE_API_KEY environment variables are set in your deployment."
        # Network errors (only if not a database error)
        elif "network" in error_str_lower or ("connection" in error_str_lower and "timeout" in error_str_lower):
            error_message = f"Network error connecting to Firebase: {error_detail}. Please check your deployment's network configuration and firewall settings allow outbound HTTPS connections."
        else:
            error_message = f"Failed to authenticate with Firebase: {error_detail}"
        
        raise HTTPException(status_code=500, detail=error_message)


@app.post("/auth/clerk", response_model=OAuthAuthResponse, tags=["Authentication"])
async def authenticate_clerk(request: ClerkAuthRequest):
    """
    Authenticate user with Clerk.
    
    Verifies the Clerk JWT token and creates/links a user profile.
    Supports optional username parameter for new account creation.
    """
    try:
        # Verify Clerk JWT token
        user_info = await verify_clerk_token(request.token)
        
        email = user_info["email"]
        provider_id = user_info["provider_id"]  # Clerk user ID
        provider = "clerk"
        
        # Use a single connection context for all queries to avoid cursor closure issues
        with engine.connect() as conn:
            # Check if profile exists with this Clerk user ID or email
            existing_profile_result = conn.execute(
                text("""
                    SET search_path = app, public;
                    SELECT id, username, email, first_name, last_name, avatar_url, provider, provider_id
                    FROM profiles
                    WHERE provider_id = :provider_id OR email = :email
                    ORDER BY CASE WHEN provider_id = :provider_id THEN 0 ELSE 1 END
                    LIMIT 1
                """),
                {"provider_id": provider_id, "email": email}
            )
            existing_profile_row = existing_profile_result.fetchone()
            existing_profile = dict(existing_profile_row._mapping) if existing_profile_row else None
            
            if existing_profile:
                # Update provider_id if not set
                if not existing_profile.get("provider_id"):
                    conn.execute(
                        text("""
                            SET search_path = app, public;
                            UPDATE profiles
                            SET provider = :provider, provider_id = :provider_id,
                                updated_at = NOW()
                            WHERE id = :id
                        """),
                        {
                            "id": existing_profile["id"],
                            "provider": provider,
                            "provider_id": provider_id
                        }
                    )
                    conn.commit()
                
                # Update username if provided and different
                username_to_use = request.username or user_info.get("username")
                if username_to_use and username_to_use != existing_profile.get("username"):
                    # Check if new username is available
                    username_check_result = conn.execute(
                        text("SELECT id FROM profiles WHERE username = :username AND id != :id"),
                        {"username": username_to_use, "id": existing_profile["id"]}
                    )
                    username_check = username_check_result.fetchone()
                    
                    if not username_check:
                        conn.execute(
                            text("""
                                SET search_path = app, public;
                                UPDATE profiles
                                SET username = :username, updated_at = NOW()
                                WHERE id = :id
                            """),
                            {"id": existing_profile["id"], "username": username_to_use}
                        )
                        conn.commit()
                        # Reload profile to get updated username
                        updated_profile_result = conn.execute(
                            text("""
                                SET search_path = app, public;
                                SELECT id, username, email, first_name, last_name, avatar_url
                                FROM profiles WHERE id = :id
                            """),
                            {"id": existing_profile["id"]}
                        )
                        updated_row = updated_profile_result.fetchone()
                        if updated_row:
                            existing_profile = dict(updated_row._mapping)
                
                return OAuthAuthResponse(
                    profile_id=existing_profile["id"],
                    username=existing_profile["username"],
                    email=existing_profile["email"],
                    first_name=existing_profile.get("first_name"),
                    last_name=existing_profile.get("last_name"),
                    avatar_url=existing_profile.get("avatar_url"),
                    is_new_user=False
                )
            
            # New user - create profile
            profile_id = uuid4()
            
            # Use provided username, Clerk username, or generate from email
            username_to_use = request.username or user_info.get("username")
            if username_to_use:
                username = username_to_use
                # Ensure username is unique
                counter = 1
                username_base = username
                while True:
                    check_result = conn.execute(
                        text("SELECT id FROM profiles WHERE username = :username"),
                        {"username": username}
                    )
                    check_row = check_result.fetchone()
                    if not check_row:
                        break
                    username = f"{username_base}{counter}"
                    counter += 1
            else:
                # Generate username from email
                username_base = email.split('@')[0].replace('.', '_').replace('-', '_')[:50]
                username = username_base
                # Ensure username is unique
                counter = 1
                while True:
                    check_result = conn.execute(
                        text("SELECT id FROM profiles WHERE username = :username"),
                        {"username": username}
                    )
                    check_row = check_result.fetchone()
                    if not check_row:
                        break
                    username = f"{username_base}{counter}"
                    counter += 1
            
            # Create profile
            conn.execute(
                text("""
                    SET search_path = app, public;
                    INSERT INTO profiles (id, user_id, username, email, provider, provider_id, 
                                        first_name, last_name, avatar_url, created_at, updated_at)
                    VALUES (:id, :user_id, :username, :email, :provider, :provider_id,
                            :first_name, :last_name, :avatar_url, NOW(), NOW())
                """),
                {
                    "id": profile_id,
                    "user_id": str(uuid4()),
                    "username": username,
                    "email": email,
                    "provider": provider,
                    "provider_id": provider_id,
                    "first_name": user_info.get("given_name"),
                    "last_name": user_info.get("family_name"),
                    "avatar_url": user_info.get("picture")
                }
            )
            conn.commit()
            
            # Initialize bandit state
            dim = feature_dim()
            identity_matrix = [[1.0 if i == j else 0.0 for j in range(dim)] for i in range(dim)]
            zero_vector = [0.0] * dim
            
            conn.execute(
                text("""
                    set search_path=app,public;
                    INSERT INTO bandit_state (profile_id, dim, A, B, updated_at)
                    VALUES (:profile_id, :dim, :a, :b, now())
                    ON CONFLICT (profile_id) DO NOTHING
                """),
                {"profile_id": profile_id, "dim": dim, "a": json.dumps(identity_matrix), "b": json.dumps(zero_vector)},
            )
            conn.commit()
            
            return OAuthAuthResponse(
                profile_id=profile_id,
                username=username,
                email=email,
                first_name=user_info.get("given_name"),
                last_name=user_info.get("family_name"),
                avatar_url=user_info.get("picture"),
                is_new_user=True
            )
    except Exception as e:
        logger.error(f"Clerk authentication error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to authenticate with Clerk: {str(e)}")


@app.post("/auth/google", response_model=OAuthAuthResponse, tags=["Authentication"])
async def authenticate_google(request: OAuthTokenRequest):
    """
    Authenticate user with Google Sign-In.
    
    Verifies the Google ID token and creates/links a user profile.
    """
    if request.provider != "google":
        raise HTTPException(status_code=400, detail="Provider mismatch")
    
    try:
        # Verify token and get user info
        user_info = await verify_google_token(request.token)
        
        if not user_info.get("email_verified"):
            raise HTTPException(status_code=400, detail="Email not verified with Google")
        
        provider_id = user_info["provider_id"]
        email = user_info["email"]
        
        # Check if profile exists with this provider_id
        existing_profile = run_sql(
            text("""
                SET search_path = app, public;
                SELECT id, username, email, first_name, last_name, avatar_url
                FROM profiles
                WHERE provider = 'google' AND provider_id = :provider_id
            """),
            {"provider_id": provider_id}
        ).mappings().first()
        
        if existing_profile:
            # Existing user - return profile
            return OAuthAuthResponse(
                profile_id=existing_profile["id"],
                username=existing_profile["username"],
                email=existing_profile["email"],
                first_name=existing_profile.get("first_name"),
                last_name=existing_profile.get("last_name"),
                avatar_url=existing_profile.get("avatar_url"),
                is_new_user=False
            )
        
        # Check if email already exists (link accounts)
        email_profile = run_sql(
            text("""
                SET search_path = app, public;
                SELECT id FROM profiles WHERE email = :email LIMIT 1
            """),
            {"email": email}
        ).mappings().first()
        
        if email_profile:
            # Link existing account
            run_sql(
                text("""
                    SET search_path = app, public;
                    UPDATE profiles
                    SET provider = 'google', provider_id = :provider_id,
                        first_name = COALESCE(first_name, :first_name),
                        last_name = COALESCE(last_name, :last_name),
                        avatar_url = COALESCE(avatar_url, :avatar_url),
                        updated_at = NOW()
                    WHERE id = :id
                """),
                {
                    "id": email_profile["id"],
                    "provider_id": provider_id,
                    "first_name": user_info.get("given_name"),
                    "last_name": user_info.get("family_name"),
                    "avatar_url": user_info.get("picture")
                }
            )
            
            updated_profile = run_sql(
                text("""
                    SET search_path = app, public;
                    SELECT id, username, email, first_name, last_name, avatar_url
                    FROM profiles WHERE id = :id
                """),
                {"id": email_profile["id"]}
            ).mappings().first()
            
            return OAuthAuthResponse(
                profile_id=updated_profile["id"],
                username=updated_profile["username"],
                email=updated_profile["email"],
                first_name=updated_profile.get("first_name"),
                last_name=updated_profile.get("last_name"),
                avatar_url=updated_profile.get("avatar_url"),
                is_new_user=False
            )
        
        # New user - create profile
        profile_id = uuid4()
        username = user_info.get("given_name", "").lower().replace(" ", "_") or f"user_{str(profile_id)[:8]}"
        
        # Ensure username is unique
        username_base = username
        counter = 1
        while run_sql(
            text("SELECT id FROM profiles WHERE username = :username"),
            {"username": username}
        ).mappings().first():
            username = f"{username_base}{counter}"
            counter += 1
        
        run_sql(
            text("""
                SET search_path = app, public;
                INSERT INTO profiles (id, user_id, username, email, first_name, last_name, avatar_url, provider, provider_id, created_at, updated_at)
                VALUES (:id, :user_id, :username, :email, :first_name, :last_name, :avatar_url, 'google', :provider_id, NOW(), NOW())
            """),
            {
                "id": profile_id,
                "user_id": uuid4(),
                "username": username,
                "email": email,
                "first_name": user_info.get("given_name"),
                "last_name": user_info.get("family_name"),
                "avatar_url": user_info.get("picture"),
                "provider_id": provider_id
            }
        )
        
        # Initialize bandit state
        dim = feature_dim()
        identity_matrix = [[1.0 if i == j else 0.0 for j in range(dim)] for i in range(dim)]
        zero_vector = [0.0] * dim
        
        run_sql(
            text("""
                SET search_path = app, public;
                INSERT INTO bandit_state (profile_id, dim, A, B, updated_at)
                VALUES (:profile_id, :dim, :a, :b, NOW())
                ON CONFLICT (profile_id) DO NOTHING
            """),
            {"profile_id": profile_id, "dim": dim, "a": json.dumps(identity_matrix), "b": json.dumps(zero_vector)},
        )
        
        return OAuthAuthResponse(
            profile_id=profile_id,
            username=username,
            email=email,
            first_name=user_info.get("given_name"),
            last_name=user_info.get("family_name"),
            avatar_url=user_info.get("picture"),
            is_new_user=True
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Google authentication error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Authentication failed: {str(e)}")


@app.post("/auth/facebook", response_model=OAuthAuthResponse, tags=["Authentication"])
async def authenticate_facebook(request: OAuthTokenRequest):
    """
    Authenticate user with Facebook Login.
    
    Verifies the Facebook access token and creates/links a user profile.
    """
    if request.provider != "facebook":
        raise HTTPException(status_code=400, detail="Provider mismatch")
    
    try:
        user_info = await verify_facebook_token(request.token)
        provider_id = user_info["provider_id"]
        email = user_info.get("email")
        
        if not email:
            raise HTTPException(status_code=400, detail="Email not provided by Facebook")
        
        # Check if profile exists
        existing_profile = run_sql(
            text("""
                SET search_path = app, public;
                SELECT id, username, email, first_name, last_name, avatar_url
                FROM profiles
                WHERE provider = 'facebook' AND provider_id = :provider_id
            """),
            {"provider_id": provider_id}
        ).mappings().first()
        
        if existing_profile:
            return OAuthAuthResponse(
                profile_id=existing_profile["id"],
                username=existing_profile["username"],
                email=existing_profile["email"],
                first_name=existing_profile.get("first_name"),
                last_name=existing_profile.get("last_name"),
                avatar_url=existing_profile.get("avatar_url"),
                is_new_user=False
            )
        
        # Check if email exists
        email_profile = run_sql(
            text("""
                SET search_path = app, public;
                SELECT id FROM profiles WHERE email = :email LIMIT 1
            """),
            {"email": email}
        ).mappings().first()
        
        if email_profile:
            run_sql(
                text("""
                    SET search_path = app, public;
                    UPDATE profiles
                    SET provider = 'facebook', provider_id = :provider_id,
                        first_name = COALESCE(first_name, :first_name),
                        last_name = COALESCE(last_name, :last_name),
                        avatar_url = COALESCE(avatar_url, :avatar_url),
                        updated_at = NOW()
                    WHERE id = :id
                """),
                {
                    "id": email_profile["id"],
                    "provider_id": provider_id,
                    "first_name": user_info.get("given_name"),
                    "last_name": user_info.get("family_name"),
                    "avatar_url": user_info.get("picture")
                }
            )
            
            updated_profile = run_sql(
                text("""
                    SET search_path = app, public;
                    SELECT id, username, email, first_name, last_name, avatar_url
                    FROM profiles WHERE id = :id
                """),
                {"id": email_profile["id"]}
            ).mappings().first()
            
            return OAuthAuthResponse(
                profile_id=updated_profile["id"],
                username=updated_profile["username"],
                email=updated_profile["email"],
                first_name=updated_profile.get("first_name"),
                last_name=updated_profile.get("last_name"),
                avatar_url=updated_profile.get("avatar_url"),
                is_new_user=False
            )
        
        # New user
        profile_id = uuid4()
        username = user_info.get("given_name", "").lower().replace(" ", "_") or f"user_{str(profile_id)[:8]}"
        
        username_base = username
        counter = 1
        while run_sql(
            text("SELECT id FROM profiles WHERE username = :username"),
            {"username": username}
        ).mappings().first():
            username = f"{username_base}{counter}"
            counter += 1
        
        run_sql(
            text("""
                SET search_path = app, public;
                INSERT INTO profiles (id, user_id, username, email, first_name, last_name, avatar_url, provider, provider_id, created_at, updated_at)
                VALUES (:id, :user_id, :username, :email, :first_name, :last_name, :avatar_url, 'facebook', :provider_id, NOW(), NOW())
            """),
            {
                "id": profile_id,
                "user_id": uuid4(),
                "username": username,
                "email": email,
                "first_name": user_info.get("given_name"),
                "last_name": user_info.get("family_name"),
                "avatar_url": user_info.get("picture"),
                "provider_id": provider_id
            }
        )
        
        # Initialize bandit state
        dim = feature_dim()
        identity_matrix = [[1.0 if i == j else 0.0 for j in range(dim)] for i in range(dim)]
        zero_vector = [0.0] * dim
        
        run_sql(
            text("""
                SET search_path = app, public;
                INSERT INTO bandit_state (profile_id, dim, A, B, updated_at)
                VALUES (:profile_id, :dim, :a, :b, NOW())
                ON CONFLICT (profile_id) DO NOTHING
            """),
            {"profile_id": profile_id, "dim": dim, "a": json.dumps(identity_matrix), "b": json.dumps(zero_vector)},
        )
        
        return OAuthAuthResponse(
            profile_id=profile_id,
            username=username,
            email=email,
            first_name=user_info.get("given_name"),
            last_name=user_info.get("family_name"),
            avatar_url=user_info.get("picture"),
            is_new_user=True
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Facebook authentication error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Authentication failed: {str(e)}")


@app.post("/auth/apple", response_model=OAuthAuthResponse, tags=["Authentication"])
async def authenticate_apple(request: OAuthTokenRequest):
    """
    Authenticate user with Sign In with Apple.
    
    Verifies the Apple ID token and creates/links a user profile.
    Note: This is a simplified implementation. For production, implement proper JWT verification.
    """
    if request.provider != "apple":
        raise HTTPException(status_code=400, detail="Provider mismatch")
    
    try:
        user_info = await verify_apple_token(request.token)
        provider_id = user_info["provider_id"]
        email = user_info.get("email")
        
        if not email:
            raise HTTPException(status_code=400, detail="Email not provided by Apple")
        
        # Check if profile exists
        existing_profile = run_sql(
            text("""
                SET search_path = app, public;
                SELECT id, username, email, first_name, last_name, avatar_url
                FROM profiles
                WHERE provider = 'apple' AND provider_id = :provider_id
            """),
            {"provider_id": provider_id}
        ).mappings().first()
        
        if existing_profile:
            return OAuthAuthResponse(
                profile_id=existing_profile["id"],
                username=existing_profile["username"],
                email=existing_profile["email"],
                first_name=existing_profile.get("first_name"),
                last_name=existing_profile.get("last_name"),
                avatar_url=None,
                is_new_user=False
            )
        
        # Check if email exists
        email_profile = run_sql(
            text("""
                SET search_path = app, public;
                SELECT id FROM profiles WHERE email = :email LIMIT 1
            """),
            {"email": email}
        ).mappings().first()
        
        if email_profile:
            run_sql(
                text("""
                    SET search_path = app, public;
                    UPDATE profiles
                    SET provider = 'apple', provider_id = :provider_id,
                        first_name = COALESCE(first_name, :first_name),
                        last_name = COALESCE(last_name, :last_name),
                        updated_at = NOW()
                    WHERE id = :id
                """),
                {
                    "id": email_profile["id"],
                    "provider_id": provider_id,
                    "first_name": user_info.get("given_name"),
                    "last_name": user_info.get("family_name")
                }
            )
            
            updated_profile = run_sql(
                text("""
                    SET search_path = app, public;
                    SELECT id, username, email, first_name, last_name, avatar_url
                    FROM profiles WHERE id = :id
                """),
                {"id": email_profile["id"]}
            ).mappings().first()
            
            return OAuthAuthResponse(
                profile_id=updated_profile["id"],
                username=updated_profile["username"],
                email=updated_profile["email"],
                first_name=updated_profile.get("first_name"),
                last_name=updated_profile.get("last_name"),
                avatar_url=None,
                is_new_user=False
            )
        
        # New user
        profile_id = uuid4()
        username = user_info.get("given_name", "").lower().replace(" ", "_") or f"user_{str(profile_id)[:8]}"
        
        username_base = username
        counter = 1
        while run_sql(
            text("SELECT id FROM profiles WHERE username = :username"),
            {"username": username}
        ).mappings().first():
            username = f"{username_base}{counter}"
            counter += 1
        
        run_sql(
            text("""
                SET search_path = app, public;
                INSERT INTO profiles (id, user_id, username, email, first_name, last_name, provider, provider_id, created_at, updated_at)
                VALUES (:id, :user_id, :username, :email, :first_name, :last_name, 'apple', :provider_id, NOW(), NOW())
            """),
            {
                "id": profile_id,
                "user_id": uuid4(),
                "username": username,
                "email": email,
                "first_name": user_info.get("given_name"),
                "last_name": user_info.get("family_name"),
                "provider_id": provider_id
            }
        )
        
        # Initialize bandit state
        dim = feature_dim()
        identity_matrix = [[1.0 if i == j else 0.0 for j in range(dim)] for i in range(dim)]
        zero_vector = [0.0] * dim
        
        run_sql(
            text("""
                SET search_path = app, public;
                INSERT INTO bandit_state (profile_id, dim, A, B, updated_at)
                VALUES (:profile_id, :dim, :a, :b, NOW())
                ON CONFLICT (profile_id) DO NOTHING
            """),
            {"profile_id": profile_id, "dim": dim, "a": json.dumps(identity_matrix), "b": json.dumps(zero_vector)},
        )
        
        return OAuthAuthResponse(
            profile_id=profile_id,
            username=username,
            email=email,
            first_name=user_info.get("given_name"),
            last_name=user_info.get("family_name"),
            avatar_url=None,
            is_new_user=True
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Apple authentication error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Authentication failed: {str(e)}")


# Run with uvicorn if executed directly
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
