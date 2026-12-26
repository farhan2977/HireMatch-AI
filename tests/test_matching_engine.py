"""
tests/test_matching_engine.py
Unit tests for Milestones 3, 4, and 5: AI Matching Engine, Multi-Job Matching, and Candidate Ranking
"""

import pytest
import numpy as np
from src.matching_engine import (
    calculate_semantic_similarity,
    calculate_skill_coverage,
    calculate_match_score,
    match_candidate_to_job,
    match_candidate_to_multiple_jobs,
    rank_candidates_for_job
)

def test_calculate_semantic_similarity_basic():
    resume = "Experienced Python developer with background in FastAPI, Docker, and machine learning."
    job = "Looking for a Python software engineer with API development skills and containerization knowledge."
    score = calculate_semantic_similarity(resume, job)
    
    assert isinstance(score, float)
    assert 0.0 <= score <= 1.0
    # Related texts should have a reasonably high similarity score
    assert score > 0.4

def test_calculate_semantic_similarity_empty():
    assert calculate_semantic_similarity("", "Python job") == 0.0
    assert calculate_semantic_similarity("Python resume", "") == 0.0

def test_calculate_skill_coverage_full_and_partial():
    candidate_skills = ["Python", "Docker", "SQL", "Git"]
    required_skills = ["Python", "Docker", "Kubernetes"]
    
    matched, missing, coverage = calculate_skill_coverage(candidate_skills, required_skills)
    
    assert set(matched) == {"Python", "Docker"}
    assert set(missing) == {"Kubernetes"}
    assert coverage == 66.67

def test_calculate_skill_coverage_empty_target():
    candidate_skills = ["Python"]
    target_skills = []
    
    matched, missing, coverage = calculate_skill_coverage(candidate_skills, target_skills)
    assert matched == []
    assert missing == []
    assert coverage == 100.0

def test_calculate_match_score_weights():
    # Test with preferred skills present (60% semantic, 30% req, 10% pref)
    # semantic=1.0 (60 pts), req=100.0 (30 pts), pref=100.0 (10 pts) -> 100.0
    score_with_prefs = calculate_match_score(1.0, 100.0, 100.0, has_preferred_skills=True)
    assert score_with_prefs == 100.0

    # Test without preferred skills (redistributed weights)
    # semantic=1.0 (65 pts), req=100.0 (35 pts) -> 100.0
    score_no_prefs = calculate_match_score(1.0, 100.0, 0.0, has_preferred_skills=False)
    assert score_no_prefs == 100.0

def test_match_candidate_to_job_comprehensive():
    candidate_data = {
        "extracted_text": "Python developer experienced in pandas and scikit-learn.",
        "skills": ["Python", "Pandas", "Scikit-Learn"]
    }
    job_data = {
        "job_description": "Seeking Python and machine learning developer skilled in pandas.",
        "required_skills": ["Python", "Pandas"],
        "preferred_skills": ["TensorFlow"]
    }
    
    result = match_candidate_to_job(candidate_data, job_data)
    
    assert "final_match_score" in result
    assert "semantic_similarity_score" in result
    assert "required_skill_coverage" in result
    assert "matched_required_skills" in result
    assert "missing_required_skills" in result
    assert "explanation" in result
    
    assert "Python" in result["matched_required_skills"]
    assert "Pandas" in result["matched_required_skills"]
    assert "TensorFlow" in result["missing_preferred_skills"]

def test_match_candidate_to_multiple_jobs_sorted():
    candidate_data = {
        "name": "Alex Smith",
        "extracted_text": "Backend Python engineer skilled in FastAPI, Docker, and SQL.",
        "skills": ["Python", "FastAPI", "Docker", "SQL"]
    }
    jobs_list = [
        {
            "job_title": "Frontend React Developer",
            "job_description": "Building UI components with React and CSS.",
            "required_skills": ["React", "CSS"],
            "preferred_skills": []
        },
        {
            "job_title": "Python Backend Engineer",
            "job_description": "Developing REST APIs with Python, FastAPI, and Docker.",
            "required_skills": ["Python", "FastAPI"],
            "preferred_skills": ["Docker", "SQL"]
        }
    ]

    sorted_jobs = match_candidate_to_multiple_jobs(candidate_data, jobs_list)

    assert len(sorted_jobs) == 2
    assert sorted_jobs[0]["job_title"] == "Python Backend Engineer"
    assert sorted_jobs[0]["final_match_score"] >= sorted_jobs[1]["final_match_score"]
    assert match_candidate_to_multiple_jobs(candidate_data, []) == []

def test_rank_candidates_for_job_sorted():
    job_data = {
        "job_title": "AI/Python Engineer",
        "job_description": "Looking for a Python developer with Pandas, Scikit-Learn, and Docker.",
        "required_skills": ["Python", "Pandas", "Docker"],
        "preferred_skills": ["Scikit-Learn"]
    }
    candidates_pool = [
        {
            "name": "Alice Johnson",
            "extracted_text": "Experienced Java developer with Spring Boot.",
            "skills": ["Java", "Spring Boot"]
        },
        {
            "name": "Charlie Brown",
            "extracted_text": "Python developer experienced in Pandas, Scikit-Learn, and Docker.",
            "skills": ["Python", "Pandas", "Scikit-Learn", "Docker"]
        }
    ]

    rankings = rank_candidates_for_job(job_data, candidates_pool)

    assert len(rankings) == 2
    assert rankings[0]["candidate_name"] == "Charlie Brown"
    assert rankings[1]["candidate_name"] == "Alice Johnson"
    assert rankings[0]["final_match_score"] > rankings[1]["final_match_score"]
    assert rank_candidates_for_job(job_data, []) == []
