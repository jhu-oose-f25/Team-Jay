# backend/classify.py
from __future__ import annotations
import hashlib
import json
import os
import time
from typing import Dict, Tuple
import logging
import re

import requests
from dataclasses import dataclass
from sqlalchemy import text
from backend.db import run_sql

logger = logging.getLogger(__name__)

# === ENV switches =============================================================
LLM_ENABLED   = os.getenv("EVENT_LLM_ENABLED", "true").lower() == "true"
LLM_PROVIDER  = os.getenv("LLM_PROVIDER", "ollama").lower()        # "ollama" | "openai"
LLM_MODEL     = os.getenv("EVENT_LLM_MODEL", "llama3.1:latest")    # ollama tag by default
LLM_TIMEOUT_S = float(os.getenv("EVENT_LLM_TIMEOUT_S", "10"))       # tight at ingest
LLM_RETRIES   = int(os.getenv("EVENT_LLM_RETRIES", "2"))
OLLAMA_HOST   = os.getenv("OLLAMA_HOST", "http://localhost:11434") # change if remote

_ALLOWED = ["big_group", "small_group", "family", "date_night", "solo"]
_CATEGORY_ALLOWED = ["Music", "Arts & Theatre", "Social", "Sports", "Academic", "Film", "Tech", "Volunteering", "Outdoors", "Food", "Other"]
_NOISE_LEVEL_ALLOWED = ["quiet", "medium", "loud"]
LLM_CHAT_PATH = "/api/chat"
LLM_GENERATE_PATH = "/api/generate"


@dataclass(frozen=True)
class LLMCallConfig:
    system: str
    user_json: str
    allowed_labels: list[str]
    chat_path: str = LLM_CHAT_PATH
    generate_path: str = LLM_GENERATE_PATH
    temperature: float = 0.2

# ── Heuristic fallback (fast, cheap) ──────────────────────────────────────────
def _heuristic_group_type(ev: Dict) -> Tuple[str, float, str]:
    title = (ev.get("title") or "").lower()
    desc  = (ev.get("description") or "").lower()
    cat   = (ev.get("category") or "").lower()
    venue = (ev.get("venue_name") or "").lower()
    text_blob = " ".join([title, desc, cat, venue])

    if any(k in text_blob for k in ["festival", "parade", "block party", "stadium", "arena"]):
        return "big_group", 0.65, "heuristic-v1"
    if any(k in text_blob for k in ["workshop", "seminar", "class", "meetup", "book club", "salon", "gallery talk"]):
        return "small_group", 0.60, "heuristic-v1"
    if any(k in text_blob for k in ["family", "kids", "children", "all ages"]):
        return "family", 0.70, "heuristic-v1"
    if any(k in text_blob for k in ["date night", "romantic", "cabaret", "jazz", "opera", "wine", "tasting"]):
        return "date_night", 0.60, "heuristic-v1"
    if any(k in text_blob for k in ["solo recital", "lecture", "exhibition", "museum", "reading"]):
        return "solo", 0.55, "heuristic-v1"
    return "small_group", 0.50, "heuristic-v1"

# ── Utilities ────────────────────────────────────────────────────────────────
_JSOBJ_RE = re.compile(r"\{.*\}", re.DOTALL)

def _extract_json(s: str) -> dict:
    """Be robust to pre/post text or code fences; parse the first {...} object."""
    s = s.strip()
    # strip code fences if present
    if s.startswith("```"):
        s = s.strip("`")
        s = s.split("\n", 1)[-1]
        if s.endswith("```"):
            s = s.rsplit("\n", 1)[0]
    try:
        return json.loads(s)
    except Exception:
        m = _JSOBJ_RE.search(s)
        if m:
            return json.loads(m.group(0))
        raise

def _sanitize_label_conf(obj: dict) -> tuple[str, float]:
    label = (obj.get("label") or "").strip()
    try:
        conf = float(obj.get("confidence", 0.0))
    except Exception:
        conf = 0.0
    if label not in _ALLOWED:
        label = "small_group"
    conf = min(max(conf, 0.0), 1.0)
    return label, conf

def _prompt_and_hash(payload: Dict) -> tuple[str, str, str]:
    system = (
        "You classify events into exactly one label from "
        f"{_ALLOWED}. Return strict JSON: "
        "{\"label\":\"<one of the allowed>\",\"confidence\":0..1}. "
        "Use title/description/category/venue as cues. If uncertain, choose the closest."
    )
    user = {
        "title": payload.get("title"),
        "description": payload.get("description"),
        "category": payload.get("category"),
        "venue_name": payload.get("venue_name"),
        "provider": payload.get("provider"),
    }
    ph = hashlib.sha256(json.dumps(user, sort_keys=True).encode()).hexdigest()[:16]
    return system, json.dumps(user, ensure_ascii=False), ph


def _call_llm_with_backoff(
    cfg: LLMCallConfig,
    *,
    parse_response,
    heuristic_fallback,
) -> Tuple[str, float, str]:
    """
    Generic LLM caller with retry and chat->generate fallback.
    parse_response: callable(body: dict) -> (label, conf, model_used)
    heuristic_fallback: callable() -> (label, conf, model_used)
    """
    if not LLM_ENABLED:
        return heuristic_fallback()

    attempt = 0
    while True:
        attempt += 1
        try:
            # Try chat first
            chat_body = {
                "model": LLM_MODEL,
                "messages": [
                    {"role": "system", "content": cfg.system},
                    {"role": "user", "content": cfg.user_json},
                ],
                "stream": False,
                "options": {"temperature": cfg.temperature},
            }
            chat_resp = requests.post(f"{OLLAMA_HOST}{cfg.chat_path}", json=chat_body, timeout=LLM_TIMEOUT_S)
            chat_resp.raise_for_status()
            return parse_response(chat_resp.json())
        except requests.HTTPError as e:
            # Fallback to generate if chat not found
            if e.response is not None and e.response.status_code == 404:
                try:
                    prompt = f"{cfg.system}\n\nUSER:\n{cfg.user_json}\n\nJSON ONLY:"
                    gen_body = {
                        "model": LLM_MODEL,
                        "prompt": prompt,
                        "options": {"temperature": 0},
                        "stream": False,
                    }
                    gen_resp = requests.post(f"{OLLAMA_HOST}{cfg.generate_path}", json=gen_body, timeout=LLM_TIMEOUT_S)
                    gen_resp.raise_for_status()
                    return parse_response(gen_resp.json())
                except Exception as gen_err:
                    logger.warning(f"LLM generate fallback failed: {gen_err}")
            else:
                logger.warning(f"LLM chat error (attempt {attempt}): {e}")
        except Exception as e:
            logger.warning(f"LLM classify error (attempt {attempt}): {e}")

        if attempt >= LLM_RETRIES:
            return heuristic_fallback()
        time.sleep(0.25)

# ── Ollama callers ───────────────────────────────────────────────────────────
def _ollama_chat(system: str, user_json: str) -> tuple[str, float, str]:
    body = {
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user",   "content": user_json},
        ],
        "stream": False,
        "options": {"temperature": 0.2},
    }
    r = requests.post(f"{OLLAMA_HOST}/api/chat", json=body, timeout=LLM_TIMEOUT_S)
    r.raise_for_status()
    data = r.json()
    content = (data.get("message", {}) or {}).get("content", "").strip()
    parsed = _extract_json(content)
    label, conf = _sanitize_label_conf(parsed)
    return label, conf, data.get("model", LLM_MODEL)

def _ollama_generate(system: str, user_json: str) -> tuple[str, float, str]:
    # Fall back to /api/generate (works on all Ollama versions)
    prompt = f"{system}\n\nUSER:\n{user_json}\n\nJSON ONLY:"
    body = {"model": LLM_MODEL, "prompt": prompt, "options": {"temperature": 0}, "stream": False}
    r = requests.post(f"{OLLAMA_HOST}/api/generate", json=body, timeout=LLM_TIMEOUT_S)
    r.raise_for_status()
    data = r.json()
    content = (data.get("response") or "").strip()
    parsed = _extract_json(content)
    label, conf = _sanitize_label_conf(parsed)
    return label, conf, data.get("model", LLM_MODEL)

def _call_llm_ollama(payload: Dict) -> Tuple[str, float, str]:
    system, user_json, _ = _prompt_and_hash(payload)
    # Prefer chat; fall back to generate on 404 / incompatible versions
    try:
        return _ollama_chat(system, user_json)
    except requests.HTTPError as e:
        if e.response is not None and e.response.status_code == 404:
            logger.info("Ollama /api/chat not found; falling back to /api/generate")
            return _ollama_generate(system, user_json)
        raise
    except Exception:
        # Generic fallback to generate if chat fails for other reasons
        logger.info("Ollama chat error; trying /api/generate fallback")
        return _ollama_generate(system, user_json)

# ── OpenAI caller (optional) ─────────────────────────────────────────────────
def _call_llm_openai(payload: Dict) -> Tuple[str, float, str]:
    import openai  # requires openai>=1.x
    client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    system, user_json, _ = _prompt_and_hash(payload)
    resp = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[{"role": "system", "content": system},
                  {"role": "user",   "content": user_json}],
        temperature=0.2,
        max_tokens=128,
        timeout=LLM_TIMEOUT_S,
    )
    content = resp.choices[0].message.content.strip()
    parsed = _extract_json(content)
    label, conf = _sanitize_label_conf(parsed)
    return label, conf, getattr(resp, "model", LLM_MODEL)

# ── Provider switch ──────────────────────────────────────────────────────────
def _call_llm(payload: Dict) -> Tuple[str, float, str]:
    if not LLM_ENABLED:
        return _heuristic_group_type(payload)

    attempt = 0
    while True:
        attempt += 1
        try:
            if LLM_PROVIDER == "ollama":
                return _call_llm_ollama(payload)
            elif LLM_PROVIDER == "openai":
                return _call_llm_openai(payload)
            else:
                logger.warning(f"Unknown LLM_PROVIDER={LLM_PROVIDER}; using heuristic.")
                return _heuristic_group_type(payload)
        except Exception as e:
            logger.warning(f"LLM classify error (attempt {attempt}): {e}")
            if attempt >= LLM_RETRIES:
                return _heuristic_group_type(payload)
            time.sleep(0.25)

# ── Public entry point used by ingestion ─────────────────────────────────────
def classify_event_group_type(event_row: Dict) -> Tuple[str, float, str, str]:
    payload = {
        "title": event_row.get("title"),
        "description": event_row.get("description"),
        "category": event_row.get("category"),
        "venue_name": event_row.get("venue_name"),
        "provider": event_row.get("provider"),
    }
    label, conf, model_used = _call_llm(payload)
    prompt_hash = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:16]
    return label, conf, model_used, prompt_hash

# ── Persistence helpers used by ingestion ────────────────────────────────────
def persist_group_type(event_id, label, confidence, model, prompt_hash):
    run_sql(text("""
        set search_path=app,public;
        UPDATE events
        SET group_type=:label,
            group_type_confidence=:conf,
            group_type_model=:model,
            group_type_updated_at=now()
        WHERE id=:eid
    """), {"eid": event_id, "label": label, "conf": confidence, "model": model})

    run_sql(text("""
        set search_path=app,public;
        INSERT INTO event_cls_audit (event_id, label, confidence, model, prompt_hash)
        VALUES (:eid, :label, :conf, :model, :ph)
    """), {"eid": event_id, "label": label, "conf": confidence, "model": model, "ph": prompt_hash})

# ── Category Classification (NEW) ────────────────────────────────────────────

def _heuristic_category(ev: Dict) -> Tuple[str, float, str]:
    """Heuristic fallback for category classification (fast, cheap)."""
    title = (ev.get("title") or "").lower()
    desc  = (ev.get("description") or "").lower()
    cat   = (ev.get("category") or "").lower()
    text_blob = " ".join([title, desc, cat])

    # Check each category by keywords
    if any(k in text_blob for k in ["concert", "music", "band", "jazz", "orchestra", "recital", "singer", "dj", "album"]):
        return "Music", 0.70, "heuristic-v1"
    if any(k in text_blob for k in ["film", "movie", "screening", "cinema", "documentary"]):
        return "Film", 0.75, "heuristic-v1"
    if any(k in text_blob for k in ["art", "gallery", "exhibition", "museum", "painting", "sculpture", "visual", "theatre", "theater", "drama", "play", "musical", "broadway", "stage"]):
        return "Arts & Theatre", 0.70, "heuristic-v1"
    if any(k in text_blob for k in ["sports", "game", "match", "tournament", "athletic", "championship", "league"]):
        return "Sports", 0.75, "heuristic-v1"
    if any(k in text_blob for k in ["lecture", "seminar", "academic", "research", "conference", "symposium", "workshop", "talk"]):
        return "Academic", 0.65, "heuristic-v1"
    if any(k in text_blob for k in ["tech", "technology", "coding", "software", "hackathon", "startup", "digital"]):
        return "Tech", 0.70, "heuristic-v1"
    if any(k in text_blob for k in ["volunteer", "charity", "community service", "fundraiser", "nonprofit"]):
        return "Volunteering", 0.75, "heuristic-v1"
    if any(k in text_blob for k in ["outdoor", "hiking", "nature", "park", "camping", "trail"]):
        return "Outdoors", 0.70, "heuristic-v1"
    if any(k in text_blob for k in ["food", "dining", "restaurant", "cooking", "culinary", "tasting", "wine"]):
        return "Food", 0.70, "heuristic-v1"
    if any(k in text_blob for k in ["party", "social", "networking", "meetup", "gathering", "mixer"]):
        return "Social", 0.60, "heuristic-v1"
    
    return "Other", 0.50, "heuristic-v1"

def _sanitize_category_conf(obj: dict) -> tuple[str, float]:
    """Sanitize LLM response for category classification."""
    label = (obj.get("category") or "").strip()
    try:
        conf = float(obj.get("confidence", 0.0))
    except Exception:
        conf = 0.0
    if label not in _CATEGORY_ALLOWED:
        label = "Other"
    conf = min(max(conf, 0.0), 1.0)
    return label, conf

def _category_prompt_and_hash(payload: Dict) -> tuple[str, str, str]:
    """Create LLM prompt for category classification."""
    system = (
        "You classify events into exactly one category from "
        f"{_CATEGORY_ALLOWED}. Return strict JSON: "
        "{\"category\":\"<one of the allowed>\",\"confidence\":0..1}. "
        "Use title/description as cues. Be specific: classify music events as 'Music', "
        "film screenings as 'Film', theatre and art exhibits as 'Arts & Theatre', etc. "
        "Only use 'Academic' for lectures/seminars/workshops. "
        "Only use 'Other' if nothing else fits."
    )
    user = {
        "title": payload.get("title"),
        "description": payload.get("description"),
    }
    ph = hashlib.sha256(json.dumps(user, sort_keys=True).encode()).hexdigest()[:16]
    return system, json.dumps(user, ensure_ascii=False), ph

def _call_llm_category_ollama(payload: Dict) -> Tuple[str, float, str]:
    """Call Ollama LLM for category classification."""
    system, user_json, _ = _category_prompt_and_hash(payload)

    def _parse(data: dict) -> tuple[str, float, str]:
        content = (data.get("message", {}) or {}).get("content", "").strip()
        parsed = _extract_json(content)
        label, conf = _sanitize_category_conf(parsed)
        return label, conf, data.get("model", LLM_MODEL)

    return _call_llm_with_backoff(
        LLMCallConfig(system=system, user_json=user_json, allowed_labels=_CATEGORY_ALLOWED),
        parse_response=_parse,
        heuristic_fallback=lambda: _heuristic_category(payload),
    )

def _call_llm_category_openai(payload: Dict) -> Tuple[str, float, str]:
    """Call OpenAI for category classification."""
    import openai
    client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    system, user_json, _ = _category_prompt_and_hash(payload)
    resp = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[{"role": "system", "content": system},
                  {"role": "user",   "content": user_json}],
        temperature=0.2,
        max_tokens=128,
        timeout=LLM_TIMEOUT_S,
    )
    content = resp.choices[0].message.content.strip()
    parsed = _extract_json(content)
    label, conf = _sanitize_category_conf(parsed)
    return label, conf, getattr(resp, "model", LLM_MODEL)

def _call_llm_category(payload: Dict) -> Tuple[str, float, str]:
    """Call LLM for category classification with fallback to heuristic."""
    if not LLM_ENABLED:
        return _heuristic_category(payload)

    attempt = 0
    while True:
        attempt += 1
        try:
            if LLM_PROVIDER == "ollama":
                return _call_llm_category_ollama(payload)
            elif LLM_PROVIDER == "openai":
                return _call_llm_category_openai(payload)
            else:
                logger.warning(f"Unknown LLM_PROVIDER={LLM_PROVIDER}; using heuristic for category.")
                return _heuristic_category(payload)
        except Exception as e:
            logger.warning(f"LLM category classify error (attempt {attempt}): {e}")
            if attempt >= LLM_RETRIES:
                return _heuristic_category(payload)
            time.sleep(0.25)

def classify_event_category(event_row: Dict) -> Tuple[str, float, str]:
    """
    Classify an event into a category using LLM or heuristics.
    
    Args:
        event_row: Dict with 'title' and 'description' keys
        
    Returns:
        Tuple of (category, confidence, model_used)
    """
    payload = {
        "title": event_row.get("title"),
        "description": event_row.get("description"),
    }
    category, confidence, model = _call_llm_category(payload)
    logger.info(f"Classified '{event_row.get('title', '')[:50]}' as '{category}' (confidence={confidence:.2f}, model={model})")
    return category, confidence, model

# ── Noise Level Classification (NEW) ─────────────────────────────────────────

def _heuristic_noise_level(ev: Dict) -> Tuple[str, float, str]:
    """Heuristic fallback for noise level classification (fast, cheap)."""
    title = (ev.get("title") or "").lower()
    desc  = (ev.get("description") or "").lower()
    cat   = (ev.get("category") or "").lower()
    text_blob = " ".join([title, desc, cat])

    # Loud events: concerts, sports, festivals, nightlife
    if any(k in text_blob for k in ["concert", "rock", "metal", "edm", "dj", "festival", "rave", "nightclub", "sports", "stadium", "arena", "game", "championship", "party", "dance club"]):
        return "loud", 0.75, "heuristic-v1"
    
    # Quiet events: libraries, galleries, readings, lectures, meditation
    if any(k in text_blob for k in ["library", "reading", "lecture", "seminar", "meditation", "yoga", "gallery", "museum", "exhibition", "film screening", "quiet", "silent", "acoustic", "chamber music", "solo recital"]):
        return "quiet", 0.70, "heuristic-v1"
    
    # Medium: theatre, workshops, cafes, networking
    if any(k in text_blob for k in ["theatre", "theater", "workshop", "class", "networking", "meetup", "cafe", "restaurant", "social", "brunch", "dinner", "jazz"]):
        return "medium", 0.65, "heuristic-v1"
    
    # Default based on category
    if cat in ["music"]:
        return "loud", 0.60, "heuristic-v1"
    elif cat in ["academic", "film"]:
        return "quiet", 0.60, "heuristic-v1"
    
    return "medium", 0.50, "heuristic-v1"

def _sanitize_noise_level_conf(obj: dict) -> tuple[str, float]:
    """Sanitize LLM response for noise level classification."""
    label = (obj.get("noise_level") or "").strip().lower()
    try:
        conf = float(obj.get("confidence", 0.0))
    except Exception:
        conf = 0.0
    if label not in _NOISE_LEVEL_ALLOWED:
        label = "medium"
    conf = min(max(conf, 0.0), 1.0)
    return label, conf

def _noise_level_prompt_and_hash(payload: Dict) -> tuple[str, str, str]:
    """Create LLM prompt for noise level classification."""
    system = (
        "You classify events into exactly one noise level from "
        f"{_NOISE_LEVEL_ALLOWED}. Return strict JSON: "
        "{\"noise_level\":\"<one of the allowed>\",\"confidence\":0..1}. "
        "Use title/description/category as cues. Guidelines: "
        "- 'loud': Concerts (rock/pop/EDM), sports games, festivals, nightclubs, dance parties "
        "- 'quiet': Libraries, lectures, film screenings, galleries, museums, readings, meditation, chamber music "
        "- 'medium': Theatre, workshops, networking events, restaurants, cafes, jazz clubs, academic talks "
        "Consider the typical environment and expected sound levels."
    )
    user = {
        "title": payload.get("title"),
        "description": payload.get("description"),
        "category": payload.get("category"),
    }
    ph = hashlib.sha256(json.dumps(user, sort_keys=True).encode()).hexdigest()[:16]
    return system, json.dumps(user, ensure_ascii=False), ph

def _call_llm_noise_level_ollama(payload: Dict) -> Tuple[str, float, str]:
    """Call Ollama LLM for noise level classification."""
    system, user_json, _ = _noise_level_prompt_and_hash(payload)

    def _parse(data: dict) -> tuple[str, float, str]:
        content = (data.get("message", {}) or {}).get("content", "").strip()
        parsed = _extract_json(content)
        label, conf = _sanitize_noise_level_conf(parsed)
        return label, conf, data.get("model", LLM_MODEL)

    return _call_llm_with_backoff(
        LLMCallConfig(system=system, user_json=user_json, allowed_labels=_NOISE_LEVEL_ALLOWED),
        parse_response=_parse,
        heuristic_fallback=lambda: _heuristic_noise_level(payload),
    )

def _call_llm_noise_level_openai(payload: Dict) -> Tuple[str, float, str]:
    """Call OpenAI for noise level classification."""
    import openai
    client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    system, user_json, _ = _noise_level_prompt_and_hash(payload)
    resp = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[{"role": "system", "content": system},
                  {"role": "user",   "content": user_json}],
        temperature=0.2,
        max_tokens=128,
        timeout=LLM_TIMEOUT_S,
    )
    content = resp.choices[0].message.content.strip()
    parsed = _extract_json(content)
    label, conf = _sanitize_noise_level_conf(parsed)
    return label, conf, getattr(resp, "model", LLM_MODEL)

def _call_llm_noise_level(payload: Dict) -> Tuple[str, float, str]:
    """Call LLM for noise level classification with fallback to heuristic."""
    if not LLM_ENABLED:
        return _heuristic_noise_level(payload)

    attempt = 0
    while True:
        attempt += 1
        try:
            if LLM_PROVIDER == "ollama":
                return _call_llm_noise_level_ollama(payload)
            elif LLM_PROVIDER == "openai":
                return _call_llm_noise_level_openai(payload)
            else:
                logger.warning(f"Unknown LLM_PROVIDER={LLM_PROVIDER}; using heuristic for noise level.")
                return _heuristic_noise_level(payload)
        except Exception as e:
            logger.warning(f"LLM noise level classify error (attempt {attempt}): {e}")
            if attempt >= LLM_RETRIES:
                return _heuristic_noise_level(payload)
            time.sleep(0.25)

def classify_event_noise_level(event_row: Dict) -> Tuple[str, float, str]:
    """
    Classify an event's anticipated noise level using LLM or heuristics.
    
    Args:
        event_row: Dict with 'title', 'description', and optionally 'category' keys
        
    Returns:
        Tuple of (noise_level, confidence, model_used)
        noise_level will be one of: "quiet", "medium", "loud"
    """
    payload = {
        "title": event_row.get("title"),
        "description": event_row.get("description"),
        "category": event_row.get("category"),
    }
    noise_level, confidence, model = _call_llm_noise_level(payload)
    logger.info(f"Classified '{event_row.get('title', '')[:50]}' as '{noise_level}' noise (confidence={confidence:.2f}, model={model})")
    return noise_level, confidence, model
