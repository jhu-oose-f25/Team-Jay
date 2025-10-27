# backend/bandit.py
from __future__ import annotations
from typing import Dict, List, Tuple, Optional
from uuid import UUID
from math import sqrt
import os, json

import numpy as np
from sqlalchemy import text

# Use try/except to support both import styles (for compatibility)
try:
    from backend.db import run_sql, engine
except ModuleNotFoundError:
    from db import run_sql, engine


# Fixed order for the 6 interest dims
INTEREST_ORDER = ["music", "arts", "volunteering", "tech", "social", "outdoors"]


# ---------------------------
# DB LOADERS / INITIALIZERS
# ---------------------------

def load_event_interest_matrix(event_ids: List[str | UUID]) -> Dict[str, Dict[str, float]]:
    """
    Return {event_id(str): {slug: weight, ...}, ...} for the given events.
    Accepts event_ids as strings or UUID objects. Uses WHERE ... = ANY(:ids).
    """
    # Normalize to UUID objects so psycopg2 adapts to uuid[]
    uuids: List[UUID] = []
    for e in event_ids:
        if isinstance(e, UUID):
            uuids.append(e)
        else:
            uuids.append(UUID(str(e)))

    rows = run_sql(
        text(
            """
            set search_path=app,public;
            select ei.event_id, i.slug, ei.weight
            from event_interests ei
            join interests i on i.id = ei.interest_id
            where ei.event_id = any(:ids)
            """
        ),
        {"ids": uuids},
    ).mappings().all()

    out: Dict[str, Dict[str, float]] = {}
    for r in rows:
        k = str(r["event_id"])
        d = out.setdefault(k, {})
        d[str(r["slug"])] = float(r["weight"])
    return out


def load_profile_vector(profile_id: UUID) -> Dict[str, float]:
    """
    Return user's interest weights as {slug: weight}
    """
    rows = run_sql(
        text(
            """
            set search_path=app,public;
            select i.slug, ui.weight
            from user_interests ui
            join interests i on i.id = ui.interest_id
            where ui.profile_id = :pid
            """
        ),
        {"pid": profile_id},
    ).mappings().all()
    return {str(r["slug"]): float(r["weight"]) for r in rows}


def ensure_bandit_state(profile_id: UUID, dim: Optional[int] = None) -> None:
    """
    Make sure a bandit_state row exists for this profile.
    Initializes with A = I, B = 0.
    """
    exists = run_sql(
        text("set search_path=app,public; select 1 from bandit_state where profile_id=:pid"),
        {"pid": profile_id},
    ).fetchone()
    if exists:
        return

    if dim is None:
        dim = run_sql(text("set search_path=app,public; select count(*) from interests")).scalar_one() or 6

    I = [[1.0 if i == j else 0.0 for j in range(dim)] for i in range(dim)]
    Z = [0.0] * dim

    run_sql(
        text(
            """
            set search_path=app,public;
            insert into bandit_state (profile_id, dim, A, B, updated_at)
            values (:pid, :dim, :A, :B, now())
            on conflict (profile_id) do nothing
            """
        ),
        {"pid": profile_id, "dim": dim, "A": json.dumps(I), "B": json.dumps(Z)},
    )


def _extract_A_B(A_json, B_json) -> Tuple[List[List[float]], List[float]]:
    """
    Handle both raw arrays and {"matrix": [...]} / {"vector": [...]} shapes.
    """
    A = A_json.get("matrix") if isinstance(A_json, dict) else A_json
    B = B_json.get("vector") if isinstance(B_json, dict) else B_json
    return A, B


def load_linucb_state(profile_id: UUID):
    """
    Load A, B, compute A^{-1} and theta for LinUCB.
    Returns (A_inv, theta, alpha) or (None, None, None) if missing.
    """
    row = run_sql(
        text("set search_path=app,public; select dim, A, B from bandit_state where profile_id=:pid"),
        {"pid": profile_id},
    ).mappings().first()
    if not row:
        return None, None, None

    A_json = row["a"]
    B_json = row["b"]
    A_list, B_list = _extract_A_B(A_json, B_json)

    A = np.array(A_list, dtype=float)
    b = np.array(B_list, dtype=float).reshape(-1, 1)

    # Safe inverse (fallback to pinv if singular)
    try:
        A_inv = np.linalg.inv(A)
    except np.linalg.LinAlgError:
        A_inv = np.linalg.pinv(A)

    theta = A_inv @ b
    alpha = float(os.getenv("LINUCB_ALPHA", "0.3"))
    return A_inv, theta, alpha


# ---------------------------
# FEATURES & SCORERS
# ---------------------------

def build_features(
    profile_vec: Dict[str, float],
    event_vec: Dict[str, float],
    *,
    recency: float,     # hours until start (can be > 0)
    distance: Optional[float],  # miles; None if unknown
) -> List[float]:
    """
    8-dim feature vector:
      0..5: per-interest overlap in INTEREST_ORDER (p*w)
      6:    recency factor  = 1 / (1 + max(hours, 0))
      7:    distance factor = 1 / (1 + max(miles,0)/10), or 1.0 if unknown
      
    If profile_vec is empty, use small exploration weights for all interests.
    """
    feats: List[float] = []
    
    # Handle empty profile case - give small exploration weights
    if not profile_vec:
        for slug in INTEREST_ORDER:
            e = event_vec.get(slug, 0.0)
            feats.append(0.1 * e)  # Small exploration weight
    else:
        for slug in INTEREST_ORDER:
            p = profile_vec.get(slug, 0.0)
            e = event_vec.get(slug, 0.0)
            feats.append(p * e)

    rec = 1.0 / (1.0 + max(recency, 0.0))
    if distance is None:
        dist = 1.0
    else:
        dist = 1.0 / (1.0 + max(distance, 0.0) / 10.0)

    feats.append(rec)
    feats.append(dist)
    return feats


def classic_score(
    profile_vec: Dict[str, float],
    event_vec: Dict[str, float],
    *,
    recency: float,
    distance: Optional[float],
) -> float:
    """
    Baseline scorer: weighted sum of interest overlap + recency + distance.
    Weights via env (defaults: 0.6, 0.3, 0.1)
    """
    feats = build_features(profile_vec, event_vec, recency=recency, distance=distance)
    w_i = float(os.getenv("W_INTEREST", "0.6"))
    w_r = float(os.getenv("W_RECENCY", "0.3"))
    w_d = float(os.getenv("W_DISTANCE", "0.1"))

    interest_sum = sum(feats[: len(INTEREST_ORDER)])
    rec = feats[-2]
    dist = feats[-1]
    return w_i * interest_sum + w_r * rec + w_d * dist


def linucb_score(A_inv, theta, alpha: float, feats: List[float]) -> float:
    """
    LinUCB score: theta^T x + alpha * sqrt(x^T A^{-1} x)
    """
    x = np.array(feats, dtype=float).reshape(-1, 1)
    est = float((theta.T @ x))
    ucb = float(alpha * np.sqrt((x.T @ A_inv @ x)))
    return est + ucb


# ---------------------------
# EXPLANATIONS
# ---------------------------

def build_explanations(
    *,
    event_title: str,
    event_vec: Dict[str, float],
    profile_vec: Dict[str, float],
) -> List[str]:
    """
    Simple textual reasons. Extend later with feedback reasons.
    """
    pairs = []
    for slug in INTEREST_ORDER:
        s = profile_vec.get(slug, 0.0) * event_vec.get(slug, 0.0)
        if s > 0:
            pairs.append((slug, s))
    pairs.sort(key=lambda t: t[1], reverse=True)

    reasons: List[str] = []
    if pairs:
        top = [name.capitalize() for name, _ in pairs[:2]]
        reasons.append("Matches: " + ", ".join(top))
    return reasons



# === Feedback + weights helpers (add to backend/bandit.py) ===
import os
from math import exp
from typing import Dict, List, Tuple
from uuid import UUID
from sqlalchemy import text
# db import already handled at top of file


def _get_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except Exception:
        return default

def get_classic_weights() -> Tuple[float, float, float]:
    """
    Read blend weights from env (normalized to sum=1).
    WEIGHT_INTEREST, WEIGHT_RECENCY, WEIGHT_FEEDBACK
    Defaults: 0.6, 0.3, 0.1
    """
    wi = _get_float("WEIGHT_INTEREST", 0.6)
    wr = _get_float("WEIGHT_RECENCY", 0.3)
    wf = _get_float("WEIGHT_FEEDBACK", 0.1)
    s = max(wi + wr + wf, 1e-9)
    return wi / s, wr / s, wf / s

def recency_score_from_hours(recency_hours: float) -> float:
    """
    Convert 'hours until event' into [0,1] where sooner = higher.
    Smooth logistic with ~3-day (72h) half-life.
    """
    return 1.0 / (1.0 + exp(recency_hours / 72.0))

def interest_overlap(profile_vec: Dict[str, float], event_vec: Dict[str, float]) -> float:
    """Simple dot product over shared slugs (already clamped 0..1 weights)."""
    return sum(event_vec.get(k, 0.0) * profile_vec.get(k, 0.0) for k in event_vec.keys())

def fetch_feedback_interest_map(profile_id: UUID) -> Dict[str, float]:
    """
    For this profile, aggregate feedback into per-interest averages:
      Δ = (rating-3)/2 in [-1,1], averaged per interest slug.
    Returns {slug -> avg_delta}. Empty dict if no feedback yet.
    """
    rows = run_sql(
        text("""
            set search_path=app,public;
            select i.slug, avg( (f.rating - 3)::float / 2.0 ) as delta
            from feedback f
            join event_interests ei on ei.event_id = f.event_id
            join interests i on i.id = ei.interest_id
            where f.profile_id = :pid
            group by i.slug
        """),
        {"pid": profile_id},
    ).mappings().all()
    return {r["slug"]: float(r["delta"]) for r in rows if r["slug"] is not None}

def feedback_score_for_event(event_vec: Dict[str, float], fb_interest_map: Dict[str, float]) -> float:
    """
    Event-level feedback score by projecting the event's interest weights
    onto the user's per-interest feedback deltas.
    """
    if not fb_interest_map:
        return 0.0
    return sum(event_vec.get(k, 0.0) * fb_interest_map.get(k, 0.0) for k in event_vec.keys())

# === Updated classic_score to include feedback and env weights ===
def classic_score(
    profile_vec: Dict[str, float],
    event_vec: Dict[str, float],
    *,
    recency: float,
    distance: Optional[float],
    feedback_component: float = 0.0,
) -> float:
    """
    Baseline scorer: weighted sum of interest overlap + recency + distance.
    Weights via env (defaults: 0.6, 0.3, 0.1)
    
    If user has no interests (empty profile_vec), fall back to recency + distance scoring.
    """
    wi, wr, wf = get_classic_weights()
    
    # Handle empty profile case
    if not profile_vec:
        # Pure recency + distance scoring when no interests
        r = recency_score_from_hours(recency)
        d = 0.0
        if distance is not None:
            d = max(0.0, min(1.0, 1.0 / (1.0 + distance / 5.0)))
            r = 0.9 * r + 0.1 * d
        return r  # Pure recency-based scoring
    
    i = interest_overlap(profile_vec, event_vec)  # [0..1] approx
    r = recency_score_from_hours(recency)        # [0..1]
    f = max(-1.0, min(1.0, feedback_component)) # [-1..1] ➜ rescale to [0..1] for blending
    f01 = 0.5 * (f + 1.0)

    # Optional small distance nudge (closer a bit better).
    d = 0.0
    if distance is not None:
        d = max(0.0, min(1.0, 1.0 / (1.0 + distance / 5.0)))
        # Fold a tiny portion into recency to avoid adding a 4th weight.
        r = 0.9 * r + 0.1 * d

    return wi * i + wr * r + wf * f01

def build_explanations(
    event_title: str,
    event_vec: Dict[str, float],
    profile_vec: Dict[str, float],
    *,
    fb_interest_map: Dict[str, float] | None = None,
) -> List[str]:
    """
    Build explanation strings for why an event was recommended.
    
    If profile_vec is empty, provide generic explanations based on recency and event properties.
    """
    reasons: List[str] = []
    
    # Handle empty profile case
    if not profile_vec:
        reasons.append("Showing events happening soon")
        
        # Add explanations based on event properties
        if event_vec.get('music', 0) > 0.5:
            reasons.append("Music event")
        if event_vec.get('arts', 0) > 0.5:
            reasons.append("Arts & culture")
        if event_vec.get('social', 0) > 0.5:
            reasons.append("Social gathering")
        if event_vec.get('outdoors', 0) > 0.5:
            reasons.append("Outdoor activity")
        if event_vec.get('tech', 0) > 0.5:
            reasons.append("Technology focused")
        if event_vec.get('volunteering', 0) > 0.5:
            reasons.append("Community service")
            
        return reasons if reasons else ["Popular event"]
    
    # Original logic for users with interests
    # Interest matches (top 2 slugs by contribution)
    contribs = []
    for slug, e_w in event_vec.items():
        u_w = profile_vec.get(slug, 0.0)
        c = e_w * u_w
        if c > 0.15:
            contribs.append((slug, c))
    contribs.sort(key=lambda x: x[1], reverse=True)
    if contribs:
        top_slugs = [s for s, _ in contribs[:2]]
        label = ", ".join(s.title() for s in top_slugs)
        reasons.append(f"Matches: {label}")

    # Feedback reason (if any positive signal overlaps this event)
    if fb_interest_map:
        pos_hits = [slug for slug, e_w in event_vec.items() if e_w > 0.2 and fb_interest_map.get(slug, 0.0) > 0.25]
        if pos_hits:
            reasons.append("You liked similar events")

    return reasons


def update_user_interests_from_feedback(
    profile_id: UUID,
    event_id: UUID,
    rating: int,
    learning_rate: float = 0.1
) -> None:
    """
    Update user interest weights based on feedback.
    
    Calculates feedback delta from rating and updates user interest weights
    based on event interest weights. Only creates new interests for positive feedback.
    """
    # Calculate feedback delta: (rating-3)/2 ∈ [-1,1]
    delta = (rating - 3) / 2.0
    
    # Get event interests for this event
    event_interests = run_sql(
        text("""
            set search_path=app,public;
            SELECT ei.interest_id, ei.weight, i.slug
            FROM event_interests ei
            JOIN interests i ON i.id = ei.interest_id
            WHERE ei.event_id = :event_id
        """),
        {"event_id": event_id}
    ).mappings().all()
    
    if not event_interests:
        return
    
    # Update each interest weight
    for ei in event_interests:
        interest_id = ei["interest_id"]
        event_weight = float(ei["weight"])
        
        # Get current user interest weight (0 if not exists)
        current_weight = run_sql(
            text("""
                set search_path=app,public;
                SELECT weight FROM user_interests 
                WHERE profile_id = :pid AND interest_id = :iid
            """),
            {"pid": profile_id, "iid": interest_id}
        ).scalar_one_or_none()
        
        if current_weight is None:
            current_weight = 0.0
        else:
            # Convert Decimal to float to avoid type mismatch
            current_weight = float(current_weight)
        
        # Calculate new weight: old + α*Δ*event_weight
        weight_update = learning_rate * delta * event_weight
        new_weight = max(0.0, min(1.0, current_weight + weight_update))
        
        # Only insert/update if there's a positive change or if we're creating a new entry
        if new_weight > current_weight or current_weight == 0.0:
            run_sql(
                text("""
                    set search_path=app,public;
                    INSERT INTO user_interests (id, profile_id, interest_id, weight, created_at, updated_at)
                    VALUES (gen_random_uuid(), :pid, :iid, :weight, now(), now())
                    ON CONFLICT (profile_id, interest_id)
                    DO UPDATE SET 
                        weight = EXCLUDED.weight,
                        updated_at = now()
                """),
                {"pid": profile_id, "iid": interest_id, "weight": new_weight}
            )


def update_bandit_state_from_feedback(
    profile_id: UUID,
    event_id: UUID,
    rating: int
) -> None:
    """
    Update bandit algorithm state based on feedback.
    
    Builds feature vector for the event and updates the LinUCB matrices
    A and B with the new feedback information.
    """
    # Ensure bandit state exists
    ensure_bandit_state(profile_id)
    
    # Get current A, B matrices
    row = run_sql(
        text("set search_path=app,public; SELECT dim, A, B FROM bandit_state WHERE profile_id = :pid"),
        {"pid": profile_id}
    ).mappings().first()
    
    if not row:
        return
    
    A_json = row["a"]
    B_json = row["b"]
    A_list, B_list = _extract_A_B(A_json, B_json)
    
    # Convert to numpy arrays
    A = np.array(A_list, dtype=float)
    B = np.array(B_list, dtype=float)
    
    # Build feature vector for this event
    profile_vec = load_profile_vector(profile_id)
    event_vec = load_event_interest_matrix([event_id]).get(str(event_id), {})
    
    # Get event details for recency and distance
    event_details = run_sql(
        text("""
            set search_path=app,public;
            SELECT start_at, city, venue_name
            FROM events 
            WHERE id = :event_id
        """),
        {"event_id": event_id}
    ).mappings().first()
    
    if not event_details:
        return
    
    # Calculate recency (hours until event)
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    start_at = event_details["start_at"]
    if start_at.tzinfo is None:
        start_at = start_at.replace(tzinfo=timezone.utc)
    recency_hours = (start_at - now).total_seconds() / 3600.0
    
    # Calculate distance (simplified)
    distance = None
    if event_details["city"] == "Baltimore":
        distance = 0.5
    elif "towson" in event_details["city"].lower():
        distance = 5.2
    else:
        distance = 10.0
    
    # Build 8-dimensional feature vector
    features = build_features(profile_vec, event_vec, recency=recency_hours, distance=distance)
    f = np.array(features, dtype=float).reshape(-1, 1)
    
    # Calculate reward: r = (rating-1)/4 ∈ [0,1]
    reward = (rating - 1) / 4.0
    
    # Update A and B matrices
    A_new = A + f @ f.T
    B_new = B + reward * f.flatten()
    
    # Store updated matrices back to database
    run_sql(
        text("""
            set search_path=app,public;
            UPDATE bandit_state 
            SET A = :A, B = :B, updated_at = now()
            WHERE profile_id = :pid
        """),
        {
            "pid": profile_id,
            "A": json.dumps(A_new.tolist()),
            "B": json.dumps(B_new.tolist())
        }
    )


def process_feedback_learning(
    profile_id: UUID,
    event_id: UUID,
    rating: int,
    learning_rate: float = 0.1
) -> None:
    """
    Process feedback learning updates in a transaction.
    
    Updates both user interests and bandit state based on feedback
    in a single database transaction for consistency.
    """
    with engine.begin() as conn:
        # Update user interests based on feedback
        update_user_interests_from_feedback(profile_id, event_id, rating, learning_rate)
        
        # Update bandit algorithm state
        update_bandit_state_from_feedback(profile_id, event_id, rating)
