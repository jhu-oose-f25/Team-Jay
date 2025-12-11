# backend/bandit.py
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from math import exp
from typing import Dict, List, Tuple, Optional
from uuid import UUID

import numpy as np
from sqlalchemy import text

# Support running as a module or direct file
try:
    from backend.db import run_sql, engine
except ModuleNotFoundError:
    from db import run_sql, engine


# ============================================================
# Constants
# ============================================================

# Fixed order for the 6 interest dims
INTEREST_ORDER = ["music", "arts", "volunteering", "tech", "social", "outdoors"]

# Simple neighborhood taxonomy for features/explanations
NEIGHBORHOODS = [
    "inner harbor",
    "fells point",
    "canton",
    "towson",
    "columbia",
    "annapolis",
    "washington",
]

TIME_BUCKETS = ["morning", "afternoon", "evening", "late"]  # 6–12, 12–17, 17–22, 22–6

GROUP_TYPES = ["big_group", "small_group", "family", "date_night", "solo"]


# ============================================================
# Small helpers (distance / neighborhood / time-of-day)
# ============================================================

def _to_neighborhood(city: str | None, venue_name: str | None) -> str | None:
    blob = " ".join([city or "", venue_name or ""]).lower()
    for n in NEIGHBORHOODS:
        if n in blob:
            return n
    return None


def _time_bucket(dt: datetime) -> str:
    h = dt.hour
    if 6 <= h < 12:
        return "morning"
    if 12 <= h < 17:
        return "afternoon"
    if 17 <= h < 22:
        return "evening"
    return "late"


def _distance_miles(city: str | None, venue_name: str | None) -> float:
    city_l = (city or "").lower()
    if city_l == "baltimore":
        return 0.5
    if "towson" in city_l:
        return 5.2
    if "columbia" in city_l:
        return 12.1
    if "annapolis" in city_l:
        return 25.8
    if "washington" in city_l:
        return 35.2
    v = (venue_name or "").lower()
    if "inner harbor" in v:
        return 0.3
    if "fells point" in v:
        return 1.2
    if "canton" in v:
        return 1.8
    return 10.0


# ============================================================
# DB LOADERS / INITIALIZERS
# ============================================================

def load_event_interest_matrix(event_ids: List[str | UUID]) -> Dict[str, Dict[str, float]]:
    """
    Return {event_id(str): {slug: weight, ...}, ...} for the given events.
    Accepts event_ids as strings or UUID objects. Uses WHERE ... = ANY(:ids).
    """
    # Normalize to UUID objects so psycopg2 adapts to uuid[]
    uuids: List[UUID] = []
    for e in event_ids:
        uuids.append(e if isinstance(e, UUID) else UUID(str(e)))

    with engine.begin() as conn:
        rows = conn.execute(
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
    with engine.begin() as conn:
        rows = conn.execute(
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
    Initializes with A = I, B = 0. Uses current feature_dim() by default.
    """
    with engine.begin() as conn:
        exists = conn.execute(
            text("set search_path=app,public; select 1 from bandit_state where profile_id=:pid"),
            {"pid": profile_id},
        ).fetchone()
        if exists:
            return

    d = dim or feature_dim()
    I = [[1.0 if i == j else 0.0 for j in range(d)] for i in range(d)]
    Z = [0.0] * d

    run_sql(
        text(
            """
            set search_path=app,public;
            insert into bandit_state (profile_id, dim, A, B, updated_at)
            values (:pid, :dim, :A, :B, now())
            on conflict (profile_id) do nothing
            """
        ),
        {"pid": profile_id, "dim": d, "A": json.dumps(I), "B": json.dumps(Z)},
    )


def _extract_A_B(A_json, B_json) -> Tuple[List[List[float]], List[float]]:
    """
    Handle both raw arrays and {"matrix": [...]} / {"vector": [...]} shapes.
    """
    A = A_json.get("matrix") if isinstance(A_json, dict) else A_json
    B = B_json.get("vector") if isinstance(B_json, dict) else B_json
    return A, B


def _pad_state(A_list: List[List[float]], B_list: List[float], new_dim: int) -> Tuple[List[List[float]], List[float]]:
    """
    If existing state is smaller than new feature dimension, pad:
      - A with identity on new axes
      - B with zeros
    """
    old_dim = len(B_list)
    if old_dim == new_dim:
        return A_list, B_list

    A = np.array(A_list, dtype=float)
    B = np.array(B_list, dtype=float)

    A_new = np.eye(new_dim)
    A_new[:old_dim, :old_dim] = A

    B_new = np.zeros(new_dim)
    B_new[:old_dim] = B

    return A_new.tolist(), B_new.tolist()


def load_linucb_state(profile_id: UUID):
    """
    Load A, B, compute A^{-1} and theta for LinUCB.
    Auto-migrates state to the current feature_dim() if needed.
    Returns (A_inv, theta, alpha) or (None, None, None) if missing.
    """
    with engine.begin() as conn:
        row = conn.execute(
            text("set search_path=app,public; select dim, A, B from bandit_state where profile_id=:pid"),
            {"pid": profile_id},
        ).mappings().first()
        if not row:
            return None, None, None

        A_json, B_json = row["a"], row["b"]
        A_list, B_list = _extract_A_B(A_json, B_json)
        target_dim = feature_dim()

        # Auto-migrate non-destructively
        if len(B_list) != target_dim:
            A_list, B_list = _pad_state(A_list, B_list, target_dim)
            conn.execute(
                text(
                    """
                    set search_path=app,public;
                    update bandit_state
                    set dim = :dim, A = :A, B = :B, updated_at = now()
                    where profile_id = :pid
                    """
                ),
                {"dim": target_dim, "A": json.dumps(A_list), "B": json.dumps(B_list), "pid": profile_id},
            )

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

def fetch_feedback_grouptype_map(profile_id: UUID) -> Dict[str, float]:
    """
    Aggregate feedback per group_type, normalized to [-1,1].
    Returns {group_type -> avg_delta} for this user.
    Uses same delta = (rating - 3)/2 convention.
    """
    with engine.begin() as conn:
        rows = conn.execute(
            text(
                """
                set search_path=app,public;
                select e.group_type, avg( (f.rating - 3)::float / 2.0 ) as delta
                from feedback f
                join events e on e.id = f.event_id
                where f.profile_id = :pid
                  and e.group_type is not null
                group by e.group_type
                """
            ),
            {"pid": profile_id},
        ).mappings().all()
    return {r["group_type"]: float(r["delta"]) for r in rows if r["group_type"] is not None}


# ============================================================
# Feature builders & scorers
# ============================================================

def build_features(
    profile_vec: Dict[str, float],
    event_vec: Dict[str, float],
    *,
    recency: float,                 # hours until start (can be > 0)
    distance: Optional[float],      # miles; None if unknown
) -> List[float]:
    """
    Legacy 8-dim feature vector:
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


def build_features_v2(
    profile_vec: Dict[str, float],
    event_vec: Dict[str, float],
    *,
    start_at: datetime,
    city: str | None,
    venue_name: str | None,
    group_type: str | None = None,                    # NEW
    fb_grouptype_map: Dict[str, float] | None = None  # NEW (optional)
) -> List[float]:
    """
    Contextual feature layout:
      [0:6)   interest overlaps (6)
      [6]     recency (1)
      [7]     distance continuous (1)
      [8:11)  distance buckets (3)
      [11:15) time-of-day one-hot (4)
      [15]    weekend (1)
      [16:..] neighborhoods one-hot (len(NEIGHBORHOODS))
      [..]    group-type one-hot (len(GROUP_TYPES)=5)           # NEW
      [..]    group-type preference scalar in [-1,1] (1)        # NEW (optional)
    """
    # 1) Interest overlaps
    feats = [profile_vec.get(s, 0.0) * event_vec.get(s, 0.0) for s in INTEREST_ORDER]

    # 2) Recency
    now = datetime.now(timezone.utc)
    dt = start_at if start_at.tzinfo else start_at.replace(tzinfo=timezone.utc)
    recency_hours = (dt - now).total_seconds() / 3600.0
    feats.append(1.0 / (1.0 + max(recency_hours, 0.0) / 72.0))

    # 3) Distance (continuous)
    dist_mi = _distance_miles(city, venue_name)
    feats.append(1.0 / (1.0 + dist_mi / 10.0))

    # 4) Distance buckets
    feats += [
        1.0 if dist_mi < 2.0 else 0.0,             # near
        1.0 if 2.0 <= dist_mi < 10.0 else 0.0,     # mid
        1.0 if dist_mi >= 10.0 else 0.0,           # far
    ]

    # 5) Time-of-day one-hot
    tb = _time_bucket(dt)
    feats += [1.0 if tb == x else 0.0 for x in TIME_BUCKETS]

    # 6) Weekend
    feats.append(1.0 if dt.weekday() >= 5 else 0.0)

    # 7) Neighborhood one-hot
    nb = _to_neighborhood(city, venue_name)
    feats += [1.0 if (nb == n) else 0.0 for n in NEIGHBORHOODS]

    # 8) Group-type one-hot  (NEW)
    gt = (group_type or "").lower()
    feats += [1.0 if gt == g else 0.0 for g in GROUP_TYPES]

    # 9) Group-type preference scalar (NEW, from feedback)
    if fb_grouptype_map is not None and gt in GROUP_TYPES:
        # delta is in [-1,1]; leave it as-is so the model can push up/down
        feats.append(float(fb_grouptype_map.get(gt, 0.0)))
    else:
        feats.append(0.0)

    return feats



def feature_dim() -> int:
    # base: 6 + 1 + 1 + 3 + 4 + 1 + len(NEIGHBORHOODS) = 16 + len(NEIGHBORHOODS)
    base = 16 + len(NEIGHBORHOODS)
    group_one_hot = len(GROUP_TYPES)        # = 5
    group_pref = 1                          # set to 0 if you skip the scalar
    return base + group_one_hot + group_pref



def linucb_score(A_inv, theta, alpha: float, feats: List[float]) -> float:
    """
    LinUCB score: theta^T x + alpha * sqrt(x^T A^{-1} x)
    """
    x = np.array(feats, dtype=float).reshape(-1, 1)
    est = float((theta.T @ x))
    ucb = float(alpha * np.sqrt((x.T @ A_inv @ x)))
    return est + ucb


# ============================================================
# Classic scorer (feedback-aware) + feedback helpers
# ============================================================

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
    """
    Simple dot product over shared slugs (already clamped 0..1 weights).
    Handles variations like "art" vs "arts" for matching.
    """
    total = 0.0
    # Normalize slugs for matching (handle singular/plural variations)
    slug_normalize = {
        "art": "arts",
        "arts": "arts",
        "music": "music",
        "tech": "tech",
        "social": "social",
        "outdoor": "outdoors",
        "outdoors": "outdoors",
        "volunteer": "volunteering",
        "volunteering": "volunteering",
    }
    
    # Create normalized versions of both vectors
    normalized_profile = {}
    for k, v in profile_vec.items():
        normalized_key = slug_normalize.get(k.lower(), k.lower())
        if normalized_key in normalized_profile:
            normalized_profile[normalized_key] = max(normalized_profile[normalized_key], v)
        else:
            normalized_profile[normalized_key] = v
    
    normalized_event = {}
    for k, v in event_vec.items():
        normalized_key = slug_normalize.get(k.lower(), k.lower())
        if normalized_key in normalized_event:
            normalized_event[normalized_key] = max(normalized_event[normalized_key], v)
        else:
            normalized_event[normalized_key] = v
    
    # Match on normalized keys
    for k in normalized_event.keys():
        if k in normalized_profile:
            total += normalized_event[k] * normalized_profile[k]
    
    return total


def fetch_feedback_interest_map(profile_id: UUID) -> Dict[str, float]:
    """
    For this profile, aggregate feedback into per-interest averages:
      Δ = (rating-3)/2 in [-1,1], averaged per interest slug.
    Returns {slug -> avg_delta}. Empty dict if no feedback yet.
    """
    with engine.begin() as conn:
        rows = conn.execute(
            text(
                """
                set search_path=app,public;
                select i.slug, avg( (f.rating - 3)::float / 2.0 ) as delta
                from feedback f
                join event_interests ei on ei.event_id = f.event_id
                join interests i on i.id = ei.interest_id
                where f.profile_id = :pid
                group by i.slug
                """
            ),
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


def classic_score(
    profile_vec: Dict[str, float],
    event_vec: Dict[str, float],
    *,
    recency: float,
    distance: Optional[float],
    feedback_component: float = 0.0,
) -> float:
    wi, wr, wf = get_classic_weights()
    i = interest_overlap(profile_vec, event_vec)  # [0..1] approx
    r = recency_score_from_hours(recency)        # [0..1]
    f = max(-1.0, min(1.0, feedback_component)) # [-1..1] ➜ rescale to [0..1] for blending
    f01 = 0.5 * (f + 1.0)

    # Optional small distance nudge (closer a bit better).
    if distance is not None:
        d = max(0.0, min(1.0, 1.0 / (1.0 + distance / 5.0)))
        r = 0.9 * r + 0.1 * d

    return wi * i + wr * r + wf * f01


# ============================================================
# Explanations
# ============================================================

# ==== Explanation helpers (feature -> human text) ====

EXPLAIN_TOP_K = int(os.getenv("EXPLAIN_TOP_K", "3"))

# Map the indices of build_features_v2() to labels
# bandit.py

def feature_labels_for_v2(
    start_at: datetime,
    city: str | None,
    venue_name: str | None,
) -> list[str]:
    """
    Labels must align exactly with build_features_v2() layout:
      [0:6)   interest overlaps (6)
      [6]     recency (1)
      [7]     distance continuous (1)
      [8:11)  distance buckets (3)
      [11:15) time-of-day one-hot (4)
      [15]    weekend (1)
      [16:..] neighborhoods one-hot (len(NEIGHBORHOODS))
      [..]    group-type one-hot (len(GROUP_TYPES))
      [..]    group-type preference scalar (1)
    """
    labels: list[str] = []

    # [0:6) interests
    labels += [f"Interest match: {s.title()}" for s in INTEREST_ORDER]

    # [6] recency
    labels.append("Soon (time proximity)")

    # [7] distance continuous
    labels.append("Close by (distance)")

    # [8:11) distance buckets
    labels += ["Near (<2mi)", "Mid (2–10mi)", "Far (≥10mi)"]

    # [11:15) time-of-day one-hot
    labels += [f"{name.title()} event" for name in TIME_BUCKETS]  # morning/afternoon/evening/late

    # [15] weekend
    labels.append("Weekend")

    # [16:..] neighborhoods
    labels += [f"In {n.title()}" for n in NEIGHBORHOODS]

    # group-type one-hot
    labels += [f"Group: {g.replace('_', ' ').title()}" for g in GROUP_TYPES]

    # group-type scalar prior
    labels.append("Prefers this group type (prior)")

    return labels


def _fmt_neighborhood(city: str | None, venue_name: str | None) -> str | None:
    nb = _to_neighborhood(city, venue_name)
    return nb.title() if nb else None


def _interest_contributions(
    event_vec: dict[str, float],
    profile_vec: dict[str, float],
    threshold: float = 0.08,
) -> list[tuple[str, float]]:
    contribs = []
    for slug, e_w in event_vec.items():
        u_w = profile_vec.get(slug, 0.0)
        c = e_w * u_w
        if c > threshold:
            contribs.append((slug, c))
    contribs.sort(key=lambda x: x[1], reverse=True)
    return contribs


def _time_reason(start_at, now: datetime) -> str | None:
    dt = start_at if start_at.tzinfo else start_at.replace(tzinfo=timezone.utc)
    hrs = (dt - now).total_seconds() / 3600.0
    if hrs <= 0:
        return "Happening now"
    if hrs <= 24:
        return "Happening today"
    return None


def _model_preference_reasons(
    theta,
    feats: list[float],
    labels: list[str],
    exclude_patterns: list[str],
) -> list[str]:
    n = min(len(feats), getattr(theta, "shape", (0, 0))[0], len(labels))
    contrib = [(labels[i], float(theta[i, 0] * feats[i])) for i in range(n)]
    contrib.sort(key=lambda t: t[1], reverse=True)

    top = [name for name, val in contrib if val > 0][:EXPLAIN_TOP_K]
    contextual = [
        name
        for name in top
        if not name.startswith("Interest match")
        and not name.startswith("Matches:")
        and not any(pattern in name for pattern in exclude_patterns)
    ]

    if not contextual:
        return []

    pref_text = "Learns you prefer: "
    max_length = 50
    combined = " · ".join(contextual)
    if len(pref_text + combined) <= max_length:
        return [pref_text + combined]

    reasons = []
    for i, name in enumerate(contextual):
        if i == 0:
            reasons.append(pref_text + name)
        else:
            reasons.append("Also prefers: " + name)
    return reasons


def _filter_explanations(reasons: list[str], final_excluded_patterns: list[str]) -> list[str]:
    seen, out = set(), []
    for r in reasons:
        if r in seen:
            continue
        r_lower = r.lower()
        for pattern in final_excluded_patterns:
            if pattern.startswith("^") and pattern.endswith("$"):
                if re.match(pattern, r_lower):
                    break
            elif pattern in r_lower:
                break
        else:
            out.append(r)
            seen.add(r)
    return out


def build_explanations_rich(
    *,
    event_title: str,
    event_vec: dict[str, float],
    profile_vec: dict[str, float],
    start_at,
    city: str | None,
    venue_name: str | None,
    group_type: str | None = None,                     # NEW
    theta=None,
    fb_interest_map: dict[str, float] | None = None,
    fb_grouptype_map: dict[str, float] | None = None,  # NEW
) -> list[str]:
    reasons: list[str] = []

    # (A) Interest-based reasons (unchanged)
    _interest_contributions(event_vec, profile_vec)

    # (B) Contextual reasons (unchanged)
    nb_name = _fmt_neighborhood(city, venue_name)
    if nb_name:
        reasons.append(f"In {nb_name}")

    now = datetime.now(timezone.utc)
    time_reason = _time_reason(start_at, now)
    if time_reason:
        reasons.append(time_reason)

    # (D) Model-driven attribution — NOW includes group-type one-hots + scalar prior
    if theta is not None:
        feats = build_features_v2(
            profile_vec,
            event_vec,
            start_at=start_at if start_at.tzinfo else start_at.replace(tzinfo=timezone.utc),
            city=city,
            venue_name=venue_name,
            group_type=group_type,                     # include group-type
            fb_grouptype_map=fb_grouptype_map,         # include scalar prior
        )
        labels = feature_labels_for_v2(start_at if start_at.tzinfo else start_at.replace(tzinfo=timezone.utc), city, venue_name)

        excluded_patterns = [
            "Interest match",
            "Matches:",
            "Near (<2mi)",
            "Mid (2–10mi)",
            "Far (≥10mi)",
            "Late event",
            "Weekend",
            "Close by (distance)",
            "Soon (time proximity)",
            "Short trip",
            "Weekend plan",
            "You liked similar events",
        ]

        reasons.extend(_model_preference_reasons(theta, feats, labels, excluded_patterns))

    final_excluded_patterns = [
        "matches:",
        "short trip",
        "weekend plan",
        "you liked similar events",
        "near (<2mi)",
        "also prefers: weekend",
        "also prefers: close by (distance)",
        "learns you prefer: near (<2mi)",
        "learns you prefer: weekend",
        "learns you prefer: close by (distance)",
        "^weekend$",
        "^close by \\(distance\\)$",
    ]

    return _filter_explanations(reasons, final_excluded_patterns)


def build_explanations(
    *,
    event_title: str,
    event_vec: Dict[str, float],
    profile_vec: Dict[str, float],
    fb_interest_map: Dict[str, float] | None = None,
) -> List[str]:
    reasons: List[str] = []
    # Interest matches (top 2 slugs by contribution)
    contribs = []
    for slug, e_w in event_vec.items():
        u_w = profile_vec.get(slug, 0.0)
        c = e_w * u_w
        if c > 0.05:
            contribs.append((slug, c))
    contribs.sort(key=lambda x: x[1], reverse=True)
    # Removed "Matches: ..." explanation

    # Feedback reason (if any positive signal overlaps this event)
    # Removed "You liked similar events" explanation

    return reasons


# ============================================================
# Learning updates from feedback
# ============================================================

def update_user_interests_from_feedback(
    profile_id: UUID,
    event_id: str,
    rating: int,
    learning_rate: float = 0.1,
) -> None:
    """
    Update user interest weights based on feedback.

    Δ = (rating - 3) / 2 ∈ [-1, 1]
    new_weight = clamp(old + α * Δ * event_interest_weight, 0..1)

    Only inserts on positive movement or new interest.
    """
    delta = (rating - 3) / 2.0

    with engine.begin() as conn:
        event_interests = conn.execute(
            text(
                """
                set search_path=app,public;
                SELECT ei.interest_id, ei.weight
                FROM event_interests ei
                JOIN events e ON e.id = ei.event_id
                WHERE e.id::text = :event_id
                """
            ),
            {"event_id": event_id},
        ).mappings().all()

        if not event_interests:
            return

        for ei in event_interests:
            interest_id = ei["interest_id"]
            event_weight = float(ei["weight"])

            current_weight = conn.execute(
                text(
                    """
                    set search_path=app,public;
                    SELECT weight
                    FROM user_interests
                    WHERE profile_id = :pid AND interest_id = :iid
                    """
                ),
                {"pid": profile_id, "iid": interest_id},
            ).scalar_one_or_none()

            old = float(current_weight) if current_weight is not None else 0.0
            new_weight = max(0.0, min(1.0, old + learning_rate * delta * event_weight))

            if new_weight > old or old == 0.0:
                conn.execute(
                    text(
                        """
                        set search_path=app,public;
                        INSERT INTO user_interests (id, profile_id, interest_id, weight, created_at, updated_at)
                        VALUES (gen_random_uuid(), :pid, :iid, :weight, now(), now())
                        ON CONFLICT (profile_id, interest_id)
                        DO UPDATE SET
                            weight = EXCLUDED.weight,
                            updated_at = now()
                        """
                    ),
                    {"pid": profile_id, "iid": interest_id, "weight": new_weight},
                )


def update_bandit_state_from_feedback(
    profile_id: UUID,
    event_id: str,
    rating: int,
) -> None:
    """
    Update LinUCB state using contextual features (v2), now including:
      - group_type one-hot
      - scalar prior from feedback on group_type ([-1,1])
    Pads A/B automatically if feature_dim() has grown.
    """
    ensure_bandit_state(profile_id)

    state = _load_bandit_state(profile_id)
    if state is None:
        return

    A, B, tgt = state

    ev = _fetch_event_context(event_id)
    if not ev:
        return

    profile_vec = load_profile_vector(profile_id)
    ev_vec = load_event_interest_matrix([event_id]).get(str(event_id), {})
    fb_grouptype_map = fetch_feedback_grouptype_map(profile_id)

    feats = build_features_v2(
        profile_vec,
        ev_vec,
        start_at=ev["start_at"],
        city=ev["city"],
        venue_name=ev["venue_name"],
        group_type=ev["group_type"],
        fb_grouptype_map=fb_grouptype_map,
    )
    f = np.array(feats, dtype=float).reshape(-1, 1)

    reward = (rating - 1) / 4.0

    A_new, B_new = _linucb_update(A, B, f, reward)

    run_sql(
        text(
            """
            set search_path=app,public;
            update bandit_state
            set dim = :dim, A = :A, B = :B, updated_at = now()
            where profile_id = :pid
            """
        ),
        {"dim": tgt, "A": json.dumps(A_new.tolist()), "B": json.dumps(B_new.tolist()), "pid": profile_id},
    )


def _load_bandit_state(profile_id: UUID) -> tuple[np.ndarray, np.ndarray, int] | None:
    with engine.begin() as conn:
        row = conn.execute(
            text("set search_path=app,public; SELECT dim, A, B FROM bandit_state WHERE profile_id = :pid"),
            {"pid": profile_id},
        ).mappings().first()
        if not row:
            return

        A_list, B_list = _extract_A_B(row["a"], row["b"])

        tgt = feature_dim()
        if len(B_list) != tgt:
            A_list, B_list = _pad_state(A_list, B_list, tgt)

        A = np.array(A_list, dtype=float)
        B = np.array(B_list, dtype=float)
        return A, B, tgt


def _fetch_event_context(event_id: str):
    with engine.begin() as conn:
        ev = conn.execute(
            text(
                """
                set search_path=app,public;
                select e.start_at, e.city, e.venue_name, e.group_type
                from events e
                where e.id::text = :eid
                """
            ),
            {"eid": event_id},
        ).mappings().first()
        return ev


def _linucb_update(A: np.ndarray, B: np.ndarray, f: np.ndarray, reward: float) -> tuple[np.ndarray, np.ndarray]:
    A_new = A + f @ f.T
    B_new = B + (reward * f.flatten())
    return A_new, B_new



def process_feedback_learning(
    profile_id: UUID,
    event_id: str,
    rating: int,
    learning_rate: float = 0.1,
) -> None:
    """
    Entry point to apply learning from a single feedback event.
    Updates both user_interests and bandit_state.
    """
    # Note: run_sql opens its own transactional context; these two updates
    # are logically sequential for now.
    update_user_interests_from_feedback(profile_id, event_id, rating, learning_rate)
    update_bandit_state_from_feedback(profile_id, event_id, rating)
