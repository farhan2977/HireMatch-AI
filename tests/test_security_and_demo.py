"""
tests/test_security_and_demo.py
Tests for Public Demo Mode privacy, session isolation, PII masking,
CSV formula-injection neutralization, PDF validation limits, and SQLite hygiene.
"""

from pathlib import Path

import fitz
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src import database
from src.demo_security import (
    add_candidate,
    add_job,
    add_match_result,
    ensure_storage_ready,
    is_demo_mode,
    load_candidates,
    load_jobs,
    load_match_history,
    mask_candidate_pii,
    mask_email,
    mask_phone,
    sanitize_csv_value,
    sanitize_dataframe_for_csv,
)
from src.resume_parser import (
    MAX_EXTRACTED_CHARS,
    MAX_PDF_BYTES,
    MAX_PDF_PAGES,
    extract_text_from_pdf,
)


def _make_pdf(pages_text: list[str]) -> bytes:
    """Create an in-memory multi-page PDF with specified page text."""
    doc = fitz.open()
    for text in pages_text:
        page = doc.new_page()
        if text:
            page.insert_text((36, 36), text)
    data = doc.tobytes()
    doc.close()
    return data


# ---------------------------------------------------------------------------
# PII Masking
# ---------------------------------------------------------------------------
def test_mask_email_and_phone():
    assert mask_email("jane.doe@example.com") == "j***@example.com"
    assert mask_email("a@example.com") == "***@example.com"
    assert mask_email(None) is None
    assert mask_email("") == ""

    assert mask_phone("+1 555-201-1003") == "***-***-1003"
    assert mask_phone("123") == "****"
    assert mask_phone(None) is None
    assert mask_phone("") == ""

    masked = mask_candidate_pii(
        {"name": "Jane Doe", "email": "jane@example.com", "phone": "+1 555-0199"}
    )
    assert masked["name"] == "Jane Doe"
    assert masked["email"] == "j***@example.com"
    assert masked["phone"] == "***-***-0199"


# ---------------------------------------------------------------------------
# CSV Formula Injection Sanitization
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "payload",
    ["=CMD|' /C calc'!A0", "+SUM(1,2)", "-10+20", "@IMPORTXML()", "\t=1+1", "\r=1+1", "  =1+1"],
)
def test_sanitize_csv_value_prefixes_formulas(payload: str):
    assert sanitize_csv_value(payload) == f"'{payload}"


def test_sanitize_csv_value_leaves_normal_values_alone():
    assert sanitize_csv_value("Jane Doe") == "Jane Doe"
    assert sanitize_csv_value(88.5) == 88.5
    assert sanitize_csv_value(None) is None


def test_convert_results_to_csv_and_dataframe_neutralize_formulas():
    df = pd.DataFrame([{"Name": "=HYPERLINK('http://evil')", "Score": 80.0}])
    safe_df = sanitize_dataframe_for_csv(df)
    assert safe_df.loc[0, "Name"].startswith("'=HYPERLINK")
    assert df.loc[0, "Name"].startswith("=HYPERLINK")  # original not mutated

    csv_out = database.convert_results_to_csv(
        [
            {
                "candidate_name": "=1+1",
                "job_title": "@role",
                "final_match_score": 75.0,
                "explanation": "+injected",
            }
        ]
    )
    assert "'=1+1" in csv_out
    assert "'@role" in csv_out
    assert "'+injected" in csv_out


# ---------------------------------------------------------------------------
# PDF Validation Limits
# ---------------------------------------------------------------------------
def test_pdf_rejects_oversized_bytes():
    oversized = b"%PDF-1.4\n" + b"0" * MAX_PDF_BYTES
    with pytest.raises(ValueError, match="5 MB"):
        extract_text_from_pdf(oversized)


def test_pdf_rejects_invalid_magic_bytes():
    with pytest.raises(ValueError, match="valid PDF"):
        extract_text_from_pdf(b"not a real pdf header %PDF-")


def test_pdf_rejects_too_many_pages():
    pdf_bytes = _make_pdf([f"Page {i}" for i in range(MAX_PDF_PAGES + 1)])
    with pytest.raises(ValueError, match=f"{MAX_PDF_PAGES} pages"):
        extract_text_from_pdf(pdf_bytes)


def test_pdf_caps_extracted_text_length():
    # Generate >50k chars across 10 pages
    long_line = ("Python developer experience summary. " * 20) + "\n"
    page_text = long_line * 10
    pdf_bytes = _make_pdf([page_text for _ in range(10)])
    extracted = extract_text_from_pdf(pdf_bytes)
    assert len(extracted) <= MAX_EXTRACTED_CHARS


# ---------------------------------------------------------------------------
# SQLite WAL Mode & Connection Closing
# ---------------------------------------------------------------------------
def test_sqlite_wal_mode_and_clean_close(tmp_path: Path):
    db_file = tmp_path / "wal_check.db"
    database.save_candidate(
        name="Synthetic Tester",
        extracted_text="Python SQL Docker",
        skills=["Python", "SQL", "Docker"],
        db_path=db_file,
    )
    assert len(database.get_all_candidates(db_file)) == 1
    with database._managed_connection(db_file) as conn:
        mode = conn.execute("PRAGMA journal_mode;").fetchone()[0]
    assert mode.lower() == "wal"
    # Unlinking immediately succeeds on Windows only when connections were closed properly
    db_file.unlink()


# ---------------------------------------------------------------------------
# Public Demo Mode Privacy & Session Isolation
# ---------------------------------------------------------------------------
def test_demo_mode_isolates_sessions_and_hides_private_db(monkeypatch, tmp_path: Path):
    private_db = tmp_path / "private.db"
    database.save_candidate(
        name="Haneena Private Test",
        extracted_text="Confidential resume content",
        skills=["Python"],
        email="private@example.com",
        phone="+1 555-999-0001",
        db_path=private_db,
    )
    monkeypatch.setattr(database, "DEFAULT_DB_PATH", private_db)
    monkeypatch.setenv("HIREMATCH_DEMO_MODE", "true")
    assert is_demo_mode() is True

    visitor_a: dict = {}
    visitor_b: dict = {}

    ensure_storage_ready(visitor_a)
    ensure_storage_ready(visitor_b)

    # Neither visitor sees private SQLite records; both get synthetic data with masked PII
    cands_a = load_candidates(visitor_a)
    assert all(c["name"] != "Haneena Private Test" for c in cands_a)
    assert len(cands_a) == 4
    assert all(c["email"].startswith(("a***@", "b***@", "c***@", "j***@")) for c in cands_a)
    assert all(c["phone"].startswith("***-***-") for c in cands_a)

    # Visitor A uploads a resume, job, and match result
    add_candidate(
        name="Visitor A Upload",
        extracted_text="Secret visitor A resume",
        skills=["Python", "SQL"],
        email="alice.visitor@example.com",
        phone="+1 555-123-4567",
        session_state=visitor_a,
    )
    add_job(
        job_title="Visitor A Job",
        job_description="Need Python",
        required_skills=["Python"],
        session_state=visitor_a,
    )
    add_match_result(
        "Visitor A Upload",
        "Visitor A Job",
        {"final_match_score": 88.0, "semantic_similarity_score": 80.0, "required_skill_coverage": 100.0},
        session_state=visitor_a,
    )

    # Visitor A sees their masked upload
    loaded_a = load_candidates(visitor_a)
    assert loaded_a[0]["name"] == "Visitor A Upload"
    assert loaded_a[0]["email"] == "a***@example.com"
    assert loaded_a[0]["phone"] == "***-***-4567"

    # Visitor B and a fresh session see NONE of Visitor A's data
    assert all(c["name"] != "Visitor A Upload" for c in load_candidates(visitor_b))
    assert all(j["job_title"] != "Visitor A Job" for j in load_jobs(visitor_b))
    assert load_match_history(visitor_b) == []

    fresh_session: dict = {}
    assert all(c["name"] != "Visitor A Upload" for c in load_candidates(fresh_session))
    assert len(load_candidates(fresh_session)) == 4

    # Private SQLite DB was NOT modified
    db_cands = database.get_all_candidates(private_db)
    assert [c["name"] for c in db_cands] == ["Haneena Private Test"]


def test_normal_mode_persists_to_sqlite(monkeypatch, tmp_path: Path):
    local_db = tmp_path / "local.db"
    monkeypatch.setenv("HIREMATCH_DEMO_MODE", "false")
    monkeypatch.setattr("src.demo_security.get_all_candidates", lambda: database.get_all_candidates(local_db))
    monkeypatch.setattr("src.demo_security.save_candidate", lambda **kw: database.save_candidate(db_path=local_db, **kw))
    monkeypatch.setattr("src.demo_security.seed_sample_data_if_empty", lambda: database.seed_sample_data_if_empty(local_db))

    assert is_demo_mode() is False
    ensure_storage_ready({})
    add_candidate(
        name="Local Candidate",
        extracted_text="Local resume text",
        skills=["Python"],
        email="local@example.com",
        phone="+1 555-333-4444",
        session_state={},
    )
    loaded = load_candidates({})
    matched = [c for c in loaded if c["name"] == "Local Candidate"]
    assert len(matched) == 1
    assert matched[0]["email"] == "local@example.com"
    assert matched[0]["phone"] == "+1 555-333-4444"


def test_apptest_demo_mode_hides_local_db_and_shows_notice(monkeypatch):
    monkeypatch.setenv("HIREMATCH_DEMO_MODE", "true")
    root = Path(__file__).resolve().parents[1]
    at = AppTest.from_file(str(root / "app.py"), default_timeout=60)
    at.run()
    assert not at.exception
    rendered_md = "\n".join(m.value for m in at.markdown)
    assert "PUBLIC DEMO MODE" in rendered_md
    assert "Haneena Resume" not in rendered_md
    # DataFrame should only contain synthetic profiles with masked contact info
    for df_el in at.dataframe:
        values = df_el.value.astype(str).to_string()
        assert "Haneena Resume" not in values
        assert "@example.com" not in values or "***@example.com" in values
