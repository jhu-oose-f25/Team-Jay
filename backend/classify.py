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
from sqlalchemy import text
from backend.db import run_sql

logger = logging.getLogger(__name__)

# === ENV switches =============================================================
LLM_ENABLED   = os.getenv("EVENT_LLM_ENABLED", "true").lower() == "true"
LLM_PROVIDER  = os.getenv("LLM_PROVIDER", "ollama").lower()        # "ollama" | "openai"
LLM_MODEL     = os.getenv("EVENT_LLM_MODEL", "llama3.1:latest")    # ollama tag by default
LLM_TIMEOUT_S = float(os.getenv("EVENT_LLM_TIMEOUT_S", "6"))       # tight at ingest
LLM_RETRIES   = int(os.getenv("EVENT_LLM_RETRIES", "2"))
OLLAMA_HOST   = os.getenv("OLLAMA_HOST", "http://localhost:11434") # change if remote

_ALLOWED = ["big_group", "small_group", "family", "date_night", "solo"]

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
