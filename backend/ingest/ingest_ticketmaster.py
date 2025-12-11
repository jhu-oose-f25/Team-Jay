from __future__ import annotations

import os
import requests
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List

try:
    # When executed as part of the backend package (preferred).
    from .db import run_sql  # type: ignore[no-redef]
except ImportError:
    # Fallback for running the script directly (python backend/ingest_ticketmaster.py).
    from db import run_sql  # type: ignore[no-redef]

TM_KEY = os.getenv("TM_API_KEY")
BASE = "https://app.ticketmaster.com/discovery/v2/events.json"

LAT, LON = 39.3302, -76.6219

def _iso_or_none(s: str | None) -> str | None:
    if not s:
        return None
    return s.replace("Z", "+00:00")

def _safe_end(start_iso: str | None) -> str | None:
    """Ensure end_at > start_at to satisfy your CHECK; add +2h when missing."""
    if not start_iso:
        return None
    try:
        dt = datetime.fromisoformat(_iso_or_none(start_iso))
        return (dt + timedelta(hours=2)).isoformat()
    except Exception:
        return None

def _min_price(ev: Dict[str, Any]) -> float | None:
    for pr in ev.get("priceRanges", []) or []:
        if "min" in pr:
            try:
                return float(pr["min"])
            except Exception:
                pass
    return None

def upsert(ev: Dict[str, Any]) -> None:
    dates = ev.get("dates") or {}
    start = dates.get("start") or {}
    start_iso = _iso_or_none(start.get("dateTime")) or start.get("localDate")
    # remember this is UTC!
    if start_iso and len(start_iso) == 10:
        start_iso = start_iso + "T00:00:00+00:00"

    end_iso = _safe_end(start_iso)

    ven = ((ev.get("_embedded") or {}).get("venues") or [{}])[0]
    loc = ven.get("location") or {}
    addr = ven.get("address") or {}
    city = (ven.get("city") or {}).get("name")
    state = (ven.get("state") or {}).get("stateCode")

    payload = {
        "provider": "ticketmaster",
        "external_id": ev["id"],
        "title": ev.get("name") or "(untitled)",
        "description": None,
        "start_at": start_iso,
        "end_at": end_iso or start_iso,  # guarantees end >= start for your constraint
        "url": ev.get("url"),
        "price": _min_price(ev),
        "category": (((ev.get("classifications") or [{}])[0]).get("segment") or {}).get("name"),
        "venue_name": ven.get("name"),
        "address_line1": addr.get("line1"),
        "city": city,
        "state": state,
        "zip": ven.get("postalCode"),
        "lat": float(loc.get("latitude")) if loc.get("latitude") else None,
        "lon": float(loc.get("longitude")) if loc.get("longitude") else None,
        "organizer_name": (ev.get("promoter") or {}).get("name"),
        "organizer_email": None,
    }

    run_sql("""
      INSERT INTO app.events (
        provider, external_id, title, description, start_at, end_at, url,
        price, category, venue_name, address_line1, city, state, zip, lat, lon,
        organizer_name, organizer_email, fetched_at, last_seen
      )
      VALUES (
        :provider, :external_id, :title, :description, :start_at, :end_at, :url,
        :price, :category, :venue_name, :address_line1, :city, :state, :zip, :lat, :lon,
        :organizer_name, :organizer_email, now(), now()
      )
      ON CONFLICT (provider, external_id) DO UPDATE SET
        title=:title, description=:description, start_at=:start_at, end_at=:end_at,
        url=:url, price=:price, category=:category, venue_name=:venue_name,
        address_line1=:address_line1, city=:city, state=:state, zip=:zip,
        lat=:lat, lon=:lon, organizer_name=:organizer_name, organizer_email=:organizer_email,
        updated_at=now(), last_seen=now()
    """, payload)

def fetch_and_ingest(radius_mi: float = 10.0, size: int = 100) -> int:
    key = (os.getenv("TM_API_KEY") or "").strip()
    if not key:
        raise SystemExit("TM_API_KEY not set.")
    total = 0

    page_size = min(size, 100)

    params = {
        "apikey": key,
        "latlong": "39.3302,-76.6219",  # JHU
        "radius": int(round(radius_mi)),
        "unit": "miles",
        "size": page_size,
        # add more filters here maybe?
    }

    resp = requests.get(BASE, params=params, timeout=30)
    if resp.status_code >= 400:
        try:
            print("[ticketmaster error]", resp.status_code, resp.json())
        except Exception:
            print("[ticketmaster error]", resp.status_code, resp.text)
        raise SystemExit("Ticketmaster request failed. See error above.")

    data = resp.json()
    events = ((data.get("_embedded") or {}).get("events") or [])
    for ev in events:
        upsert(ev)
        total += 1

    return total


def main(radius_mi: float, size: int):
    count = fetch_and_ingest(radius_mi=radius_mi, size=size)
    print(f"[done] upserted {count} Ticketmaster events within {radius_mi} mi of JHU")

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Ingest Ticketmaster events into app.events")
    ap.add_argument("--radius-mi", type=float, default=10.0, help="Search radius in miles from JHU")
    ap.add_argument("--size", type=int, default=100, help="Max events to ingest")
    args = ap.parse_args()
    main(args.radius_mi, args.size)
