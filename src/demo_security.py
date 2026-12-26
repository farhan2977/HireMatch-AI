"""
src/demo_security.py
Public Demo Mode, PII masking, CSV formula-injection sanitization, and
session-scoped temporary storage helpers for HireMatch AI.

When HIREMATCH_DEMO_MODE=true:
- No shared SQLite reads or writes occur for candidates, jobs, or match history.
- Visitors start with synthetic demonstration records only.
- Uploaded/manual resumes, jobs, and match evaluations stay strictly inside the
  visitor's own st.session_state and expire when the session ends.
- Email addresses and phone numbers are masked across the UI and CSV exports.
"""

from __future__ import annotations

import copy
import os
import re
from typing import Any, MutableMapping

import pandas as pd

from src.database import (
    get_all_candidates,
    get_all_jobs,
    get_match_history,
    save_candidate,
    save_job,
    save_match_result,
    seed_sample_data_if_empty,
)

MAX_DEMO_CANDIDATES = 25
MAX_DEMO_JOBS = 25
MAX_DEMO_HISTORY = 100

_TRUTHY = {"1", "true", "yes", "on"}
_CSV_DANGEROUS_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


# ---------------------------------------------------------------------------
# Environment Mode Flag
# ---------------------------------------------------------------------------
def is_demo_mode() -> bool:
    """Return True when Public Demo Mode is enabled via HIREMATCH_DEMO_MODE."""
    return os.environ.get("HIREMATCH_DEMO_MODE", "").strip().lower() in _TRUTHY


# ---------------------------------------------------------------------------
# PII Masking Helpers
# ---------------------------------------------------------------------------
def mask_email(email: str | None) -> str | None:
    """Mask the local part of an email address (e.g. 'j***@example.com')."""
    if not email:
        return email
    cleaned = str(email).strip()
    if not cleaned:
        return cleaned
    if "@" not in cleaned:
        return "***"
    local, domain = cleaned.split("@", 1)
    if len(local) <= 1:
        masked_local = "***"
    else:
        masked_local = f"{local[0]}***"
    return f"{masked_local}@{domain}"


def mask_phone(phone: str | None) -> str | None:
    """Mask a phone number while keeping only the last 4 digits."""
    if not phone:
        return phone
    cleaned = str(phone).strip()
    if not cleaned:
        return cleaned
    digits = re.sub(r"\D", "", cleaned)
    if len(digits) < 4:
        return "****"
    return f"***-***-{digits[-4:]}"


def mask_candidate_pii(candidate: dict[str, Any]) -> dict[str, Any]:
    """Return a shallow copy of a candidate dict with masked email and phone."""
    masked = dict(candidate)
    masked["email"] = mask_email(candidate.get("email"))
    masked["phone"] = mask_phone(candidate.get("phone"))
    return masked


# ---------------------------------------------------------------------------
# CSV Formula Injection Sanitization (CWE-1236)
# ---------------------------------------------------------------------------
def sanitize_csv_value(value: Any) -> Any:
    """Prefix spreadsheet-formula triggers with a single quote."""
    if not isinstance(value, str) or not value:
        return value
    if value.lstrip(" ").startswith(_CSV_DANGEROUS_PREFIXES):
        return f"'{value}"
    return value


def sanitize_dataframe_for_csv(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of df with all string/object cells neutralized for CSV export."""
    safe_df = df.copy()
    for col in safe_df.columns:
        if pd.api.types.is_object_dtype(safe_df[col]) or pd.api.types.is_string_dtype(safe_df[col]):
            safe_df[col] = safe_df[col].map(sanitize_csv_value)
    return safe_df


# ---------------------------------------------------------------------------
# Synthetic Public Demo Seed Data (Never Reads Local SQLite)
# ---------------------------------------------------------------------------
_SYNTHETIC_TIMESTAMP = "2026-01-15T10:00:00+00:00"


def get_synthetic_candidates() -> list[dict[str, Any]]:
    """Return fresh synthetic candidate profiles for Public Demo Mode."""
    raw = [
        {
            "id": 4,
            "name": "Alice Johnson",
            "email": "alice.johnson@example.com",
            "phone": "+1 555-201-1004",
            "extracted_text": (
                "Experienced Java and enterprise software developer working with "
                "relational databases, SQL, Git, and Linux servers."
            ),
            "skills": ["Java", "SQL", "Git", "Linux"],
            "created_at": _SYNTHETIC_TIMESTAMP,
        },
        {
            "id": 3,
            "name": "Jane Doe",
            "email": "jane.doe@example.com",
            "phone": "+1 555-201-1003",
            "extracted_text": (
                "Software engineer with 2 years of experience building Python web apps, "
                "REST APIs using FastAPI, and data analysis using Pandas and Scikit-learn. "
                "Familiar with Git and Docker."
            ),
            "skills": ["Python", "FastAPI", "Pandas", "Scikit-learn", "Git", "Docker"],
            "created_at": _SYNTHETIC_TIMESTAMP,
        },
        {
            "id": 2,
            "name": "Bob Williams",
            "email": "bob.williams@example.com",
            "phone": "+1 555-201-1002",
            "extracted_text": (
                "Backend Python developer skilled in Pandas, NumPy, SQL, REST APIs, "
                "and Docker containerization for production data pipelines."
            ),
            "skills": ["Python", "Pandas", "NumPy", "SQL", "REST APIs", "Docker"],
            "created_at": _SYNTHETIC_TIMESTAMP,
        },
        {
            "id": 1,
            "name": "Charlie Brown",
            "email": "charlie.brown@example.com",
            "phone": "+1 555-201-1001",
            "extracted_text": (
                "AI and Python developer with hands-on experience in Machine Learning, "
                "Pandas, Scikit-Learn, FastAPI, SQL, and Docker containerization."
            ),
            "skills": ["Python", "Machine Learning", "Pandas", "Scikit-learn", "FastAPI", "SQL", "Docker"],
            "created_at": _SYNTHETIC_TIMESTAMP,
        },
    ]
    return [mask_candidate_pii(copy.deepcopy(c)) for c in raw]


def get_synthetic_jobs() -> list[dict[str, Any]]:
    """Return fresh synthetic job openings for Public Demo Mode."""
    raw = [
        {
            "id": 2,
            "job_title": "Python Backend Engineer",
            "job_description": (
                "Developing robust REST APIs and data services with Python, FastAPI, SQL, and Docker."
            ),
            "required_skills": ["Python", "FastAPI", "SQL"],
            "preferred_skills": ["Docker", "Git"],
            "total_detected_skills": 5,
            "created_at": _SYNTHETIC_TIMESTAMP,
        },
        {
            "id": 1,
            "job_title": "AI / Machine Learning Engineer",
            "job_description": (
                "Looking for a Python and Machine Learning Engineer with strong experience "
                "in Pandas, Scikit-learn, SQL, and Docker. FastAPI and AWS are a bonus."
            ),
            "required_skills": ["Python", "Machine Learning", "Pandas", "Scikit-learn", "Docker"],
            "preferred_skills": ["FastAPI", "SQL", "AWS"],
            "total_detected_skills": 8,
            "created_at": _SYNTHETIC_TIMESTAMP,
        },
    ]
    return copy.deepcopy(raw)


def get_synthetic_match_history() -> list[dict[str, Any]]:
    """Return fresh empty match history list for a new demo session."""
    return []


# ---------------------------------------------------------------------------
# Mode-Aware Storage Facade (Session-Scoped in Demo, SQLite in Normal Mode)
# ---------------------------------------------------------------------------
def _resolve_state(session_state: MutableMapping[str, Any] | None) -> MutableMapping[str, Any]:
    if session_state is not None:
        return session_state
    import streamlit as st

    return st.session_state


def _next_id(items: list[dict[str, Any]]) -> int:
    return max((int(item.get("id", 0)) for item in items), default=0) + 1


def ensure_storage_ready(session_state: MutableMapping[str, Any] | None = None) -> None:
    """Initialize session-scoped synthetic demo data or local SQLite database."""
    if is_demo_mode():
        state = _resolve_state(session_state)
        if "demo_candidates" not in state:
            state["demo_candidates"] = get_synthetic_candidates()
        if "demo_jobs" not in state:
            state["demo_jobs"] = get_synthetic_jobs()
        if "demo_match_history" not in state:
            state["demo_match_history"] = get_synthetic_match_history()
        return
    seed_sample_data_if_empty()


def load_candidates(session_state: MutableMapping[str, Any] | None = None) -> list[dict[str, Any]]:
    """Return candidates from visitor session (masked) in Demo Mode, or SQLite locally."""
    if is_demo_mode():
        ensure_storage_ready(session_state)
        state = _resolve_state(session_state)
        items = list(state.get("demo_candidates", []))
        items.sort(key=lambda c: int(c.get("id", 0)), reverse=True)
        return [mask_candidate_pii(copy.deepcopy(c)) for c in items]
    return get_all_candidates()


def add_candidate(
    name: str,
    extracted_text: str,
    skills: list[str],
    email: str | None = None,
    phone: str | None = None,
    session_state: MutableMapping[str, Any] | None = None,
) -> int:
    """Save candidate strictly to session state in Demo Mode, or SQLite locally."""
    if is_demo_mode():
        ensure_storage_ready(session_state)
        state = _resolve_state(session_state)
        items: list[dict[str, Any]] = list(state.get("demo_candidates", []))
        new_id = _next_id(items)
        from datetime import datetime

        record = mask_candidate_pii(
            {
                "id": new_id,
                "name": (name or "").strip() or "Unnamed Candidate",
                "email": email,
                "phone": phone,
                "extracted_text": extracted_text,
                "skills": list(skills or []),
                "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            }
        )
        items.insert(0, record)
        if len(items) > MAX_DEMO_CANDIDATES:
            items = items[:MAX_DEMO_CANDIDATES]
        state["demo_candidates"] = items
        return new_id
    return save_candidate(
        name=name,
        extracted_text=extracted_text,
        skills=skills,
        email=email,
        phone=phone,
    )


def load_jobs(session_state: MutableMapping[str, Any] | None = None) -> list[dict[str, Any]]:
    """Return jobs from visitor session in Demo Mode, or SQLite locally."""
    if is_demo_mode():
        ensure_storage_ready(session_state)
        state = _resolve_state(session_state)
        items = list(state.get("demo_jobs", []))
        items.sort(key=lambda j: int(j.get("id", 0)), reverse=True)
        return copy.deepcopy(items)
    return get_all_jobs()


def add_job(
    job_title: str,
    job_description: str,
    required_skills: list[str],
    preferred_skills: list[str] | None = None,
    session_state: MutableMapping[str, Any] | None = None,
) -> int:
    """Save job strictly to session state in Demo Mode, or SQLite locally."""
    if is_demo_mode():
        ensure_storage_ready(session_state)
        state = _resolve_state(session_state)
        items: list[dict[str, Any]] = list(state.get("demo_jobs", []))
        new_id = _next_id(items)
        from datetime import datetime

        req = list(required_skills or [])
        pref = list(preferred_skills or [])
        record = {
            "id": new_id,
            "job_title": (job_title or "").strip() or "Untitled Role",
            "job_description": job_description,
            "required_skills": req,
            "preferred_skills": pref,
            "total_detected_skills": len(set(req + pref)),
            "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        }
        items.insert(0, record)
        if len(items) > MAX_DEMO_JOBS:
            items = items[:MAX_DEMO_JOBS]
        state["demo_jobs"] = items
        return new_id
    return save_job(
        job_title=job_title,
        job_description=job_description,
        required_skills=required_skills,
        preferred_skills=preferred_skills,
    )


def load_match_history(session_state: MutableMapping[str, Any] | None = None) -> list[dict[str, Any]]:
    """Return match history from visitor session in Demo Mode, or SQLite locally."""
    if is_demo_mode():
        ensure_storage_ready(session_state)
        state = _resolve_state(session_state)
        items = list(state.get("demo_match_history", []))
        items.sort(key=lambda h: int(h.get("id", 0)), reverse=True)
        return copy.deepcopy(items)
    return get_match_history()


def add_match_result(
    candidate_name: str,
    job_title: str,
    match_result: dict[str, Any],
    session_state: MutableMapping[str, Any] | None = None,
) -> int:
    """Save match result strictly to session state in Demo Mode, or SQLite locally."""
    if is_demo_mode():
        ensure_storage_ready(session_state)
        state = _resolve_state(session_state)
        items: list[dict[str, Any]] = list(state.get("demo_match_history", []))
        new_id = _next_id(items)
        from datetime import datetime

        record = {
            "id": new_id,
            "candidate_name": (candidate_name or "").strip() or "Unnamed Candidate",
            "job_title": (job_title or "").strip() or "Untitled Role",
            "final_match_score": float(match_result.get("final_match_score", 0.0)),
            "semantic_similarity_score": float(match_result.get("semantic_similarity_score", 0.0)),
            "required_skill_coverage": float(match_result.get("required_skill_coverage", 0.0)),
            "preferred_skill_coverage": float(match_result.get("preferred_skill_coverage", 0.0)),
            "matched_required_skills": list(match_result.get("matched_required_skills", [])),
            "missing_required_skills": list(match_result.get("missing_required_skills", [])),
            "matched_preferred_skills": list(match_result.get("matched_preferred_skills", [])),
            "missing_preferred_skills": list(match_result.get("missing_preferred_skills", [])),
            "explanation": str(match_result.get("explanation", "")),
            "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        }
        items.insert(0, record)
        if len(items) > MAX_DEMO_HISTORY:
            items = items[:MAX_DEMO_HISTORY]
        state["demo_match_history"] = items
        return new_id
    return save_match_result(
        candidate_name=candidate_name,
        job_title=job_title,
        match_result=match_result,
    )
