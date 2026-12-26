"""
src/database.py
Milestones 6–11: Lightweight Local SQLite Persistence & CSV Export Utilities for HireMatch AI.
Uses Python's built-in sqlite3 module and Pandas for zero-cost local storage and export.
"""

from contextlib import contextmanager
import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

import pandas as pd

_PROJECT_ROOT = Path(__file__).resolve().parents[1]


def get_data_dir() -> Path:
    """Return the writable data directory (overridable via HIREMATCH_DATA_DIR)."""
    override = os.environ.get("HIREMATCH_DATA_DIR", "").strip()
    return Path(override) if override else _PROJECT_ROOT / "data"


def get_db_path() -> Path:
    """Return the SQLite database file path (overridable via HIREMATCH_DB_PATH)."""
    override = os.environ.get("HIREMATCH_DB_PATH", "").strip()
    return Path(override) if override else get_data_dir() / "hirematch.db"


def get_jobs_dir() -> Path:
    """Return the directory for saved job JSON exports (overridable via HIREMATCH_JOBS_DIR)."""
    override = os.environ.get("HIREMATCH_JOBS_DIR", "").strip()
    return Path(override) if override else get_data_dir() / "jobs"


# Default local SQLite database file path
DEFAULT_DB_PATH = get_db_path()


def _set_private_permissions(path: Path, mode: int) -> None:
    """Best-effort owner-only permissions on POSIX systems."""
    if os.name != "posix":
        return
    try:
        os.chmod(path, mode)
    except OSError:
        pass


def get_connection(db_path: Path | str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Create and return a SQLite connection with row access by column name."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    _set_private_permissions(path.parent, 0o700)
    conn = sqlite3.connect(str(path), timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=30000;")
    _set_private_permissions(path, 0o600)
    return conn


@contextmanager
def _managed_connection(db_path: Path | str = DEFAULT_DB_PATH) -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection that always commits/rolls back and closes cleanly."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | str = DEFAULT_DB_PATH) -> None:
    """Initialize SQLite tables for candidates, jobs, and match_history."""
    with _managed_connection(db_path) as conn:
        cursor = conn.cursor()

        # 1. Candidates Table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS candidates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT,
                phone TEXT,
                extracted_text TEXT NOT NULL,
                skills_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )

        # 2. Jobs Table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_title TEXT NOT NULL,
                job_description TEXT NOT NULL,
                required_skills_json TEXT NOT NULL,
                preferred_skills_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )

        # 3. Match History Table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS match_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_name TEXT NOT NULL,
                job_title TEXT NOT NULL,
                final_match_score REAL NOT NULL,
                semantic_similarity_score REAL NOT NULL,
                required_skill_coverage REAL NOT NULL,
                preferred_skill_coverage REAL NOT NULL,
                matched_required_skills_json TEXT NOT NULL,
                missing_required_skills_json TEXT NOT NULL,
                matched_preferred_skills_json TEXT NOT NULL,
                missing_preferred_skills_json TEXT NOT NULL,
                explanation TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


# ---------------------------------------------------------------------------
# Candidate Persistence Functions
# ---------------------------------------------------------------------------
def save_candidate(
    name: str,
    extracted_text: str,
    skills: list[str],
    email: str | None = None,
    phone: str | None = None,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> int:
    """Save a parsed candidate profile to SQLite and return the new row ID."""
    init_db(db_path)
    created_at = datetime.now().astimezone().isoformat(timespec="seconds")
    skills_json = json.dumps(skills or [])

    with _managed_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO candidates (name, email, phone, extracted_text, skills_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (name.strip() or "Unnamed Candidate", email, phone, extracted_text, skills_json, created_at),
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_all_candidates(db_path: Path | str = DEFAULT_DB_PATH) -> list[dict[str, Any]]:
    """Return all saved candidates ordered from newest to oldest."""
    init_db(db_path)
    with _managed_connection(db_path) as conn:
        rows = conn.execute("SELECT * FROM candidates ORDER BY id DESC").fetchall()

    candidates = []
    for row in rows:
        candidates.append(
            {
                "id": row["id"],
                "name": row["name"],
                "email": row["email"],
                "phone": row["phone"],
                "extracted_text": row["extracted_text"],
                "skills": json.loads(row["skills_json"]),
                "created_at": row["created_at"],
            }
        )
    return candidates


# ---------------------------------------------------------------------------
# Job Description Persistence Functions
# ---------------------------------------------------------------------------
def save_job(
    job_title: str,
    job_description: str,
    required_skills: list[str],
    preferred_skills: list[str] | None = None,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> int:
    """Save an analyzed job description to SQLite and return the new row ID."""
    init_db(db_path)
    created_at = datetime.now().astimezone().isoformat(timespec="seconds")
    req_json = json.dumps(required_skills or [])
    pref_json = json.dumps(preferred_skills or [])

    with _managed_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO jobs (job_title, job_description, required_skills_json, preferred_skills_json, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (job_title.strip() or "Untitled Role", job_description, req_json, pref_json, created_at),
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_all_jobs(db_path: Path | str = DEFAULT_DB_PATH) -> list[dict[str, Any]]:
    """Return all saved job descriptions ordered from newest to oldest."""
    init_db(db_path)
    with _managed_connection(db_path) as conn:
        rows = conn.execute("SELECT * FROM jobs ORDER BY id DESC").fetchall()

    jobs = []
    for row in rows:
        req = json.loads(row["required_skills_json"])
        pref = json.loads(row["preferred_skills_json"])
        jobs.append(
            {
                "id": row["id"],
                "job_title": row["job_title"],
                "job_description": row["job_description"],
                "required_skills": req,
                "preferred_skills": pref,
                "total_detected_skills": len(set(req + pref)),
                "created_at": row["created_at"],
            }
        )
    return jobs


# ---------------------------------------------------------------------------
# Match History Persistence Functions
# ---------------------------------------------------------------------------
def save_match_result(
    candidate_name: str,
    job_title: str,
    match_result: dict[str, Any],
    db_path: Path | str = DEFAULT_DB_PATH,
) -> int:
    """Persist a single match result into the match_history table."""
    init_db(db_path)
    created_at = datetime.now().astimezone().isoformat(timespec="seconds")

    with _managed_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO match_history (
                candidate_name,
                job_title,
                final_match_score,
                semantic_similarity_score,
                required_skill_coverage,
                preferred_skill_coverage,
                matched_required_skills_json,
                missing_required_skills_json,
                matched_preferred_skills_json,
                missing_preferred_skills_json,
                explanation,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                candidate_name.strip() or "Unnamed Candidate",
                job_title.strip() or "Untitled Role",
                float(match_result.get("final_match_score", 0.0)),
                float(match_result.get("semantic_similarity_score", 0.0)),
                float(match_result.get("required_skill_coverage", 0.0)),
                float(match_result.get("preferred_skill_coverage", 0.0)),
                json.dumps(match_result.get("matched_required_skills", [])),
                json.dumps(match_result.get("missing_required_skills", [])),
                json.dumps(match_result.get("matched_preferred_skills", [])),
                json.dumps(match_result.get("missing_preferred_skills", [])),
                str(match_result.get("explanation", "")),
                created_at,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_match_history(db_path: Path | str = DEFAULT_DB_PATH) -> list[dict[str, Any]]:
    """Return all saved match history records ordered from newest to oldest."""
    init_db(db_path)
    with _managed_connection(db_path) as conn:
        rows = conn.execute("SELECT * FROM match_history ORDER BY id DESC").fetchall()

    history = []
    for row in rows:
        history.append(
            {
                "id": row["id"],
                "candidate_name": row["candidate_name"],
                "job_title": row["job_title"],
                "final_match_score": row["final_match_score"],
                "semantic_similarity_score": row["semantic_similarity_score"],
                "required_skill_coverage": row["required_skill_coverage"],
                "preferred_skill_coverage": row["preferred_skill_coverage"],
                "matched_required_skills": json.loads(row["matched_required_skills_json"]),
                "missing_required_skills": json.loads(row["missing_required_skills_json"]),
                "matched_preferred_skills": json.loads(row["matched_preferred_skills_json"]),
                "missing_preferred_skills": json.loads(row["missing_preferred_skills_json"]),
                "explanation": row["explanation"],
                "created_at": row["created_at"],
            }
        )
    return history


# ---------------------------------------------------------------------------
# Sample Data Seeding & CSV Export Utilities
# ---------------------------------------------------------------------------
def seed_sample_data_if_empty(db_path: Path | str = DEFAULT_DB_PATH) -> None:
    """Populate starter candidates and jobs if the database is completely empty."""
    init_db(db_path)
    existing_candidates = get_all_candidates(db_path)
    existing_jobs = get_all_jobs(db_path)

    if not existing_candidates:
        sample_candidates = [
            {
                "name": "Charlie Brown",
                "email": "charlie.brown@example.com",
                "phone": "+1 555-201-1001",
                "extracted_text": (
                    "AI and Python developer with hands-on experience in Machine Learning, "
                    "Pandas, Scikit-Learn, FastAPI, SQL, and Docker containerization."
                ),
                "skills": ["Python", "Machine Learning", "Pandas", "Scikit-learn", "FastAPI", "SQL", "Docker"],
            },
            {
                "name": "Bob Williams",
                "email": "bob.williams@example.com",
                "phone": "+1 555-201-1002",
                "extracted_text": (
                    "Backend Python developer skilled in Pandas, NumPy, SQL, REST APIs, "
                    "and Docker containerization for production data pipelines."
                ),
                "skills": ["Python", "Pandas", "NumPy", "SQL", "REST APIs", "Docker"],
            },
            {
                "name": "Jane Doe",
                "email": "jane.doe@example.com",
                "phone": "+1 555-201-1003",
                "extracted_text": (
                    "Software engineer with 2 years of experience building Python web apps, "
                    "REST APIs using FastAPI, and data analysis using Pandas and Scikit-learn. "
                    "Familiar with Git and Docker."
                ),
                "skills": ["Python", "FastAPI", "Pandas", "Scikit-learn", "Git", "Docker"],
            },
            {
                "name": "Alice Johnson",
                "email": "alice.johnson@example.com",
                "phone": "+1 555-201-1004",
                "extracted_text": (
                    "Experienced Java and enterprise software developer working with "
                    "relational databases, SQL, Git, and Linux servers."
                ),
                "skills": ["Java", "SQL", "Git", "Linux"],
            },
        ]
        for cand in sample_candidates:
            save_candidate(
                name=cand["name"],
                extracted_text=cand["extracted_text"],
                skills=cand["skills"],
                email=cand["email"],
                phone=cand["phone"],
                db_path=db_path,
            )

    if not existing_jobs:
        sample_jobs = [
            {
                "job_title": "AI / Machine Learning Engineer",
                "job_description": (
                    "Looking for a Python and Machine Learning Engineer with strong experience "
                    "in Pandas, Scikit-learn, SQL, and Docker. FastAPI and AWS are a bonus."
                ),
                "required_skills": ["Python", "Machine Learning", "Pandas", "Scikit-learn", "Docker"],
                "preferred_skills": ["FastAPI", "SQL", "AWS"],
            },
            {
                "job_title": "Python Backend Engineer",
                "job_description": (
                    "Developing robust REST APIs and data services with Python, FastAPI, SQL, and Docker."
                ),
                "required_skills": ["Python", "FastAPI", "SQL"],
                "preferred_skills": ["Docker", "Git"],
            },
        ]
        for job in sample_jobs:
            save_job(
                job_title=job["job_title"],
                job_description=job["job_description"],
                required_skills=job["required_skills"],
                preferred_skills=job["preferred_skills"],
                db_path=db_path,
            )


def convert_results_to_csv(results: list[dict[str, Any]]) -> str:
    """Convert a list of match or ranking result dictionaries into a CSV string via Pandas."""
    if not results:
        return ""

    rows = []
    for idx, item in enumerate(results, 1):
        row: dict[str, Any] = {"Rank": idx}
        if "candidate_name" in item:
            row["Candidate Name"] = item["candidate_name"]
        if "job_title" in item:
            row["Job Title"] = item["job_title"]
        row["Final Match Score"] = item.get("final_match_score", 0.0)
        row["Semantic Similarity (%)"] = item.get("semantic_similarity_score", 0.0)
        row["Required Skill Coverage (%)"] = item.get("required_skill_coverage", 0.0)
        row["Preferred Skill Coverage (%)"] = item.get("preferred_skill_coverage", 0.0)
        row["Matched Required Skills"] = ", ".join(item.get("matched_required_skills", []))
        row["Missing Required Skills"] = ", ".join(item.get("missing_required_skills", []))
        row["Matched Preferred Skills"] = ", ".join(item.get("matched_preferred_skills", []))
        row["Missing Preferred Skills"] = ", ".join(item.get("missing_preferred_skills", []))
        row["Explanation"] = item.get("explanation", "")
        if "created_at" in item:
            row["Timestamp"] = item["created_at"]
        rows.append(row)

    df = pd.DataFrame(rows)
    for col in df.columns:
        if pd.api.types.is_object_dtype(df[col]) or pd.api.types.is_string_dtype(df[col]):
            df[col] = df[col].map(
                lambda v: (
                    f"'{v}"
                    if isinstance(v, str) and v and v.lstrip(" ").startswith(("=", "+", "-", "@", "\t", "\r"))
                    else v
                )
            )
    return df.to_csv(index=False)
