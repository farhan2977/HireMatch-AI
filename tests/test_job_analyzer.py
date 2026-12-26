from src.job_analyzer import (
    analyze_job_description,
    extract_job_title,
    extract_preferred_skills,
    extract_required_skills,
)


def test_aliases_and_case_insensitive_matching():
    result = analyze_job_description("Need PYTHON, sklearn, SQL and RESTful APIs")
    assert result["required_skills"] == ["Python", "SQL", "Scikit-learn", "REST APIs"]
    assert result["total_detected_skills"] == 4


def test_required_and_preferred_sections_are_separated():
    description = """Required Skills:
Python, SQL
Preferred Skills:
PyTorch, AWS
"""
    assert extract_required_skills(description) == ["Python", "SQL"]
    assert extract_preferred_skills(description) == ["PyTorch", "AWS"]


def test_avoids_java_inside_javascript():
    assert extract_required_skills("JavaScript developer") == ["JavaScript"]


def test_title_uses_supplied_title_then_description_heading():
    assert extract_job_title("Job Title: Data Engineer") == "Data Engineer"
    assert extract_job_title("Job Title: Data Engineer", "Platform Engineer") == "Platform Engineer"


def test_analyzer_preserves_description_and_title():
    description = "Must have Python."
    result = analyze_job_description(description, "Python Engineer")
    assert result["job_title"] == "Python Engineer"
    assert result["job_description"] == description
