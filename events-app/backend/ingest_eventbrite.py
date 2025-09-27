# backend/ingest_eventbrite_min.py
import os, time, requests
from typing import Dict, Any, List, Tuple
from math import radians, sin, cos, asin, sqrt
from datetime import datetime, timezone
from backend.db import run_sql

BASE = "https://www.eventbriteapi.com/v3"
TOKEN = os.environ["EB_PRIVATE_TOKEN"]
HEADERS = {"Authorization": f"Bearer {TOKEN}"}

# Anchor: JHU Homewood
ANCHOR_LAT = 39.3302
ANCHOR_LON = -76.6219

def list_my_orgs():
    r = requests.get(f"{BASE}/users/me/organizations/", headers=HEADERS, timeout=30)
    r.raise_for_status()
    return r.json().get("organizations", [])

def iter_org_events(org_id: str):
    continuation = None
    while True:
        params = {"status": "live", "expand": "organizer,venue,category"}
        if continuation:
            params["continuation"] = continuation
        r = requests.get(f"{BASE}/organizations/{org_id}/events/", headers=HEADERS, params=params, timeout=30)
        r.raise_for_status()
        data = r.json()
        for ev in data.get("events", []):
            yield ev
        pg = data.get("pagination", {})
        if not pg.get("has_more_items"):
            break
        continuation = pg.get("continuation")
        time.sleep(0.2)

# ---------- helpers ----------
def _parse_dt(s: str) -> datetime:
    # EB gives '...Z' or '+00:00'; make it aware
    if s.endswith("Z"):
        s = s.replace("Z", "+00:00")
    return datetime.fromisoformat(s)

def haversine_mi(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 3958.7613  # miles
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat/2)**2 + cos(radians(lat1))*cos(radians(lat2))*sin(dlon/2)**2
    return 2 * R * asin(sqrt(a))

def event_distance_mi(ev: Dict[str, Any]) -> tuple[bool, float | None]:
    v = ev.get("venue") or {}
    lat = v.get("latitude")
    lon = v.get("longitude")
    if lat and lon:
        try:
            return True, haversine_mi(ANCHOR_LAT, ANCHOR_LON, float(lat), float(lon))
        except ValueError:
            pass
    # Fallback: city= Baltimore, MD accepted (distance unknown)
    addr = (v.get("address") or {})
    if (addr.get("city") or "").lower() == "baltimore" and (addr.get("region") or "").upper() in ("MD", "MARYLAND"):
        return True, None
    return False, None

def upsert_event(ev: Dict[str, Any]) -> str:
    name = ev.get("name") or {}
    venue = ev.get("venue") or {}
    addr  = (venue.get("address") or {})
    org   = ev.get("organizer") or {}
    cat   = ev.get("category") or {}

    payload = {
        "provider": "eventbrite",
        "external_id": ev["id"],
        "title": name.get("text") or name.get("html") or "(untitled)",
        "description": (ev.get("description") or {}).get("text"),
        "start_at": ev["start"]["utc"],
        "end_at": ev["end"]["utc"],
        "url": ev.get("url"),
        "price": None,  # add later if you parse ticket classes
        "category": cat.get("name"),
        "venue_name": venue.get("name"),
        "address_line1": addr.get("address_1"),
        "city": addr.get("city"),
        "state": addr.get("region"),
        "zip": addr.get("postal_code"),
        "lat": float(venue["latitude"])  if venue.get("latitude")  else None,
        "lon": float(venue["longitude"]) if venue.get("longitude") else None,
        "organizer_name": org.get("name"),
        "organizer_email": org.get("email"),
    }

    return run_sql("""
      INSERT INTO app.events (
        provider, external_id, title, description, start_at, end_at, url,
        price, category, venue_name, address_line1, city, state, zip, lat, lon,
        organizer_name, organizer_email
      )
      VALUES (
        :provider, :external_id, :title, :description, :start_at, :end_at, :url,
        :price, :category, :venue_name, :address_line1, :city, :state, :zip, :lat, :lon,
        :organizer_name, :organizer_email
      )
      ON CONFLICT (provider, external_id) DO UPDATE SET
        title            = EXCLUDED.title,
        description      = EXCLUDED.description,
        start_at         = EXCLUDED.start_at,
        end_at           = EXCLUDED.end_at,
        url              = EXCLUDED.url,
        price            = EXCLUDED.price,
        category         = EXCLUDED.category,
        venue_name       = EXCLUDED.venue_name,
        address_line1    = EXCLUDED.address_line1,
        city             = EXCLUDED.city,
        state            = EXCLUDED.state,
        zip              = EXCLUDED.zip,
        lat              = EXCLUDED.lat,
        lon              = EXCLUDED.lon,
        organizer_name   = EXCLUDED.organizer_name,
        organizer_email  = EXCLUDED.organizer_email,
        updated_at       = now()
      RETURNING id
    """, payload).scalar_one()

def collect_near_jhu(org_id: str, radius_mi: float = 10.0, limit: int = 100) -> List[Dict[str, Any]]:
    out: List[tuple[datetime, float | None, Dict[str, Any]]] = []
    now_utc = datetime.now(timezone.utc)
    for ev in iter_org_events(org_id):
        if ev.get("online_event"):   # skip online-only
            continue
        try:
            start_dt = _parse_dt(ev["start"]["utc"])
            if start_dt < now_utc:   # ignore past
                continue
        except Exception:
            continue

        ok, dist = event_distance_mi(ev)
        if not ok:
            continue
        if dist is not None and dist > radius_mi:
            continue

        out.append((start_dt, dist, ev))

    # soonest first, then nearest (unknown distance last)
    out.sort(key=lambda t: (t[0], t[1] if t[1] is not None else 9e9))
    return [ev for _, _, ev in out[:limit]]

def main(org_id: str | None = None, radius_mi: float = 10.0, limit: int = 100):
    if not TOKEN:
        raise SystemExit("EB_PRIVATE_TOKEN not set in environment.")
    if not org_id:
        orgs = list_my_orgs()
        if not orgs:
            raise SystemExit("No organizations found for this token.")
        org_id = orgs[0]["id"]
        print(f"[info] Using organization {org_id} — {orgs[0].get('name')}")

    picks = collect_near_jhu(org_id, radius_mi=radius_mi, limit=limit)

    inserted = 0
    for ev in picks:
        upsert_event(ev)
        inserted += 1
    print(f"[done] upserted {inserted} events within {radius_mi} mi of JHU (limit {limit})")

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--org", help="Eventbrite organization id (default: first org)")
    ap.add_argument("--radius-mi", type=float, default=10.0)
    ap.add_argument("--limit", type=int, default=100)
    args = ap.parse_args()
    main(args.org, radius_mi=args.radius_mi, limit=args.limit)
