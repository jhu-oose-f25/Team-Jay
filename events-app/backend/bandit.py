# backend/bandit.py
from __future__ import annotations
from typing import Dict, List, Tuple, Optional
from uuid import UUID
from math import sqrt
import os, json

import numpy as np
from sqlalchemy import text

from backend.db import run_sql, engine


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
    """
    feats: List[float] = []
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
from backend.db import run_sql, engine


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
    distance: float | None = None,
    feedback_component: float = 0.0,
) -> float:
    wi, wr, wf = get_classic_weights()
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
    reasons: List[str] = []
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
