"""
tests/test_database.py
Unit tests for Milestones 6–11: SQLite Database Persistence and CSV Export Utilities.
"""

from pathlib import Path

from src.database import (
    convert_results_to_csv,
    get_all_candidates,
    get_all_jobs,
    get_match_history,
    init_db,
    save_candidate,
    save_job,
    save_match_result,
    seed_sample_data_if_empty,
)


def test_candidate_and_job_sqlite_persistence(tmp_path: Path):
    """Verify candidates and jobs persist and round-trip accurately in SQLite."""
    db_file = tmp_path / "test_hirematch.db"
    init_db(db_file)

    cand_id = save_candidate(
        name="Jane Doe",
        extracted_text="Python developer with FastAPI and Docker.",
        skills=["Python", "FastAPI", "Docker"],
        email="jane@example.com",
        phone="555-0100",
        db_path=db_file,
    )
    assert cand_id == 1

    candidates = get_all_candidates(db_file)
    assert len(candidates) == 1
    assert candidates[0]["name"] == "Jane Doe"
    assert candidates[0]["skills"] == ["Python", "FastAPI", "Docker"]
    assert candidates[0]["email"] == "jane@example.com"

    job_id = save_job(
        job_title="Backend Engineer",
        job_description="Need Python and FastAPI.",
        required_skills=["Python", "FastAPI"],
        preferred_skills=["Docker"],
        db_path=db_file,
    )
    assert job_id == 1

    jobs = get_all_jobs(db_file)
    assert len(jobs) == 1
    assert jobs[0]["job_title"] == "Backend Engineer"
    assert jobs[0]["required_skills"] == ["Python", "FastAPI"]
    assert jobs[0]["preferred_skills"] == ["Docker"]
    assert jobs[0]["total_detected_skills"] == 3


def test_match_history_persistence_and_csv_export(tmp_path: Path):
    """Verify match results save to SQLite and export cleanly to CSV via Pandas."""
    db_file = tmp_path / "test_matches.db"
    sample_match = {
        "final_match_score": 88.5,
        "semantic_similarity_score": 82.0,
        "required_skill_coverage": 100.0,
        "preferred_skill_coverage": 93.0,
        "matched_required_skills": ["Python", "Pandas"],
        "missing_required_skills": [],
        "matched_preferred_skills": ["Docker"],
        "missing_preferred_skills": [],
        "explanation": "Match Score is 88.5/100.",
    }

    row_id = save_match_result("Jane Doe", "Data Scientist", sample_match, db_path=db_file)
    assert row_id == 1

    history = get_match_history(db_file)
    assert len(history) == 1
    assert history[0]["candidate_name"] == "Jane Doe"
    assert history[0]["job_title"] == "Data Scientist"
    assert history[0]["final_match_score"] == 88.5
    assert history[0]["matched_required_skills"] == ["Python", "Pandas"]

    csv_output = convert_results_to_csv(history)
    assert "Jane Doe" in csv_output
    assert "Data Scientist" in csv_output
    assert "88.5" in csv_output
    assert "Python, Pandas" in csv_output


def test_seed_sample_data_if_empty(tmp_path: Path):
    """Verify starter sample candidates and jobs are seeded only when DB is empty."""
    db_file = tmp_path / "test_seed.db"
    seed_sample_data_if_empty(db_file)

    cands = get_all_candidates(db_file)
    jobs = get_all_jobs(db_file)
    assert len(cands) >= 3
    assert len(jobs) >= 2

    # Calling a second time should not duplicate records
    seed_sample_data_if_empty(db_file)
    assert len(get_all_candidates(db_file)) == len(cands)
    assert len(get_all_jobs(db_file)) == len(jobs)
