"""
src/matching_engine.py
Milestones 3, 4, and 5: AI Matching Engine, Multi-Job Matching, and Candidate Ranking for HireMatch AI.
Combines local sentence-transformer semantic similarity with explicit skill coverage.
"""

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer

# Global variable to cache the model in memory after first load (lazy loading)
_EMBEDDING_MODEL = None
MODEL_NAME = "all-MiniLM-L6-v2"


def load_embedding_model(model_name: str = MODEL_NAME) -> SentenceTransformer:
    """
    Loads the SentenceTransformer model lazily to respect memory constraints (8 GB RAM).
    Uses local cache first when available to avoid unnecessary network calls.
    """
    global _EMBEDDING_MODEL
    if _EMBEDDING_MODEL is None:
        print(f"Loading embedding model '{model_name}' locally...")
        try:
            _EMBEDDING_MODEL = SentenceTransformer(model_name, local_files_only=True)
        except Exception:
            _EMBEDDING_MODEL = SentenceTransformer(model_name)
    return _EMBEDDING_MODEL


def generate_embedding(text: str) -> np.ndarray:
    """
    Generates a 384-dimensional vector embedding for a given text string.
    """
    if not text or not isinstance(text, str) or not text.strip():
        return np.zeros(384)
    model = load_embedding_model()
    # encode returns a numpy array
    embedding = model.encode(text, convert_to_numpy=True)
    return embedding


def calculate_semantic_similarity(resume_text: str, job_description: str) -> float:
    """
    Calculates cosine similarity between resume text and job description text.
    Returns a float between 0.0 and 1.0.
    """
    if (
        not resume_text
        or not isinstance(resume_text, str)
        or not resume_text.strip()
        or not job_description
        or not isinstance(job_description, str)
        or not job_description.strip()
    ):
        return 0.0

    emb_resume = generate_embedding(resume_text).reshape(1, -1)
    emb_job = generate_embedding(job_description).reshape(1, -1)

    similarity = cosine_similarity(emb_resume, emb_job)[0][0]
    # Clip between 0.0 and 1.0 to handle floating point edge cases
    return float(np.clip(similarity, 0.0, 1.0))


def calculate_skill_coverage(candidate_skills: list, target_skills: list) -> tuple:
    """
    Finds matched and missing skills between candidate skills and job target skills.
    Performs case-insensitive matching.

    Returns:
        matched_skills (list): Skills present in both lists
        missing_skills (list): Target skills missing from candidate list
        coverage_percentage (float): Percentage of target skills matched (0.0 to 100.0)
    """
    candidate_skills = candidate_skills or []
    target_skills = target_skills or []

    # Normalize to lowercase for robust matching
    cand_lower = {s.strip().lower() for s in candidate_skills if isinstance(s, str) and s.strip()}
    target_lower = {s.strip().lower() for s in target_skills if isinstance(s, str) and s.strip()}

    if not target_lower:
        return [], [], 100.0  # If no skills required/preferred, full coverage by default

    matched_lower = target_lower.intersection(cand_lower)
    missing_lower = target_lower.difference(cand_lower)

    # Map back to original capitalization from target list while preserving order
    original_target_map = {
        s.strip().lower(): s.strip() for s in target_skills if isinstance(s, str) and s.strip()
    }
    target_order = list(
        dict.fromkeys(s.strip().lower() for s in target_skills if isinstance(s, str) and s.strip())
    )
    matched_skills = [original_target_map[s] for s in target_order if s in matched_lower]
    missing_skills = [original_target_map[s] for s in target_order if s in missing_lower]

    coverage_percentage = (len(matched_skills) / len(target_order)) * 100.0
    return matched_skills, missing_skills, round(coverage_percentage, 2)


def calculate_match_score(
    semantic_sim: float,
    req_coverage: float,
    pref_coverage: float,
    has_preferred_skills: bool = True,
) -> float:
    """
    Calculates the weighted final match score (0-100 scale).
    Default weights:
        - Semantic Similarity: 60%
        - Required Skill Coverage: 30%
        - Preferred Skill Coverage: 10%

    If has_preferred_skills is False, the 10% preferred weight is proportionally
    redistributed between semantic similarity (65%) and required coverage (35%).
    """
    if has_preferred_skills:
        w_semantic = 0.60
        w_required = 0.30
        w_preferred = 0.10
        score = (
            (semantic_sim * 100.0 * w_semantic)
            + (req_coverage * w_required)
            + (pref_coverage * w_preferred)
        )
    else:
        # Redistribute preferred weight proportionally (60/90 = 66.6%, 30/90 = 33.3% roughly, or simple split)
        w_semantic = 0.65
        w_required = 0.35
        score = (semantic_sim * 100.0 * w_semantic) + (req_coverage * w_required)

    return round(float(np.clip(score, 0.0, 100.0)), 2)


def match_candidate_to_job(candidate_data: dict, job_data: dict) -> dict:
    """
    Comprehensive matching function combining semantic similarity and skill coverage.

    Args:
        candidate_data: dict containing at least 'extracted_text' (or 'text') and 'skills' (or 'technical_skills')
        job_data: dict containing 'job_description', 'required_skills', 'preferred_skills'

    Returns:
        dict with full breakdown, scores, matched/missing skills, and explanation.
    """
    candidate_data = candidate_data or {}
    job_data = job_data or {}

    resume_text = candidate_data.get("extracted_text") or candidate_data.get("text", "") or ""
    candidate_skills = (
        candidate_data.get("skills")
        if "skills" in candidate_data
        else candidate_data.get("technical_skills", [])
    ) or []

    job_desc = job_data.get("job_description", "") or ""
    required_skills = job_data.get("required_skills", []) or []
    preferred_skills = job_data.get("preferred_skills", []) or []

    # 1. Semantic Similarity
    semantic_sim = calculate_semantic_similarity(resume_text, job_desc)

    # 2. Required Skill Coverage
    matched_req, missing_req, req_cov = calculate_skill_coverage(candidate_skills, required_skills)

    # 3. Preferred Skill Coverage
    has_prefs = len(preferred_skills) > 0
    if has_prefs:
        matched_pref, missing_pref, pref_cov = calculate_skill_coverage(
            candidate_skills, preferred_skills
        )
    else:
        matched_pref, missing_pref, pref_cov = [], [], 0.0

    # 4. Final Score
    final_score = calculate_match_score(
        semantic_sim, req_cov, pref_cov, has_preferred_skills=has_prefs
    )

    return {
        "final_match_score": final_score,
        "semantic_similarity_score": round(semantic_sim * 100.0, 2),
        "required_skill_coverage": req_cov,
        "preferred_skill_coverage": pref_cov,
        "matched_required_skills": matched_req,
        "missing_required_skills": missing_req,
        "matched_preferred_skills": matched_pref,
        "missing_preferred_skills": missing_pref,
        "has_preferred_skills": has_prefs,
        "explanation": (
            f"Match Score is {final_score}/100, driven by a semantic text similarity of "
            f"{round(semantic_sim * 100, 1)}%, required skill coverage of {req_cov}% "
            f"({len(matched_req)}/{len(required_skills)} required skills matched), "
            f"and preferred skill coverage of {pref_cov}%."
        ),
    }


def match_candidate_to_multiple_jobs(candidate_data: dict, jobs_list: list[dict]) -> list[dict]:
    """
    Milestone 4: Evaluates one candidate against multiple jobs and returns results
    sorted from highest to lowest final_match_score.
    """
    if not jobs_list:
        return []

    results = []
    for job in jobs_list:
        match_res = match_candidate_to_job(candidate_data, job)
        match_res["job_title"] = job.get("job_title", "Untitled Role")
        results.append(match_res)

    results.sort(key=lambda x: x["final_match_score"], reverse=True)
    return results


def rank_candidates_for_job(job_data: dict, candidates_list: list[dict]) -> list[dict]:
    """
    Milestone 5: Evaluates multiple candidates against a single job opening and returns
    a ranked list sorted from highest to lowest final_match_score.
    """
    if not candidates_list:
        return []

    rankings = []
    for idx, candidate in enumerate(candidates_list, 1):
        match_res = match_candidate_to_job(candidate, job_data)
        match_res["candidate_name"] = (
            candidate.get("name")
            or candidate.get("candidate_name")
            or f"Candidate #{idx}"
        )
        rankings.append(match_res)

    rankings.sort(key=lambda x: x["final_match_score"], reverse=True)
    return rankings
