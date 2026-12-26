"""Rule-based extraction of titles and technical skills from job descriptions."""

import re
from typing import Any


# Canonical skill names are returned even when common aliases appear in text.
SKILL_ALIASES = {
    "Python": ["Python"],
    "Java": ["Java"],
    "C++": ["C++", "C plus plus"],
    "C#": ["C#", "C sharp"],
    "JavaScript": ["JavaScript", "JS"],
    "TypeScript": ["TypeScript"],
    "SQL": ["SQL"],
    "Machine Learning": ["Machine Learning", "ML"],
    "Deep Learning": ["Deep Learning"],
    "NLP": ["NLP", "Natural Language Processing"],
    "PyTorch": ["PyTorch"],
    "TensorFlow": ["TensorFlow"],
    "Scikit-learn": ["Scikit-learn", "Scikit learn", "sklearn"],
    "Pandas": ["Pandas"],
    "NumPy": ["NumPy", "Numerical Python"],
    "OpenCV": ["OpenCV"],
    "FastAPI": ["FastAPI"],
    "Flask": ["Flask"],
    "REST APIs": ["REST APIs", "REST API", "RESTful APIs", "RESTful API"],
    "Git": ["Git"],
    "Docker": ["Docker"],
    "Kubernetes": ["Kubernetes", "K8s"],
    "AWS": ["AWS", "Amazon Web Services"],
    "Azure": ["Azure", "Microsoft Azure"],
    "Google Cloud": ["Google Cloud", "GCP"],
    "Linux": ["Linux"],
    "HTML": ["HTML"],
    "CSS": ["CSS"],
    "Bash": ["Bash", "Shell scripting"],
    "MongoDB": ["MongoDB"],
    "PostgreSQL": ["PostgreSQL", "Postgres"],
    "Redis": ["Redis"],
    "Apache Spark": ["Apache Spark", "Spark"],
}


def _find_skills(text: str) -> list[str]:
    """Find canonical taxonomy entries while respecting word boundaries."""
    found = []
    for canonical, aliases in SKILL_ALIASES.items():
        for alias in aliases:
            # Lookarounds handle punctuation aliases such as C++ and prevent
            # matches inside words such as "Java" in "JavaScript".
            pattern = re.compile(
                r"(?<![A-Za-z0-9])" + re.escape(alias) + r"(?![A-Za-z0-9])",
                re.IGNORECASE,
            )
            if pattern.search(text):
                found.append(canonical)
                break
    return found


def extract_job_title(description: str, supplied_title: str = "") -> str:
    """Return entered title or infer a title from a leading title line."""
    if supplied_title.strip():
        return supplied_title.strip()
    for line in description.splitlines():
        cleaned = line.strip().strip("#*- ")
        match = re.match(r"^(?:job title|position|role)\s*:\s*(.+)$", cleaned, re.I)
        if match:
            return match.group(1).strip()
    return ""


def _section_spans(description: str, kind: str) -> list[tuple[int, int]]:
    """Find text spans labeled as required or preferred skill sections."""
    heading_pattern = re.compile(
        r"(?im)^\s*(?:[-*#]+\s*)?([^\n:]{2,80}):\s*$"
    )
    lines = [
        match for match in heading_pattern.finditer(description)
        if re.search(r"required|must[- ]have|minimum qualifications|preferred|nice[- ]to[- ]have|bonus|desired", match.group(1), re.I)
    ]
    spans = []
    for index, line in enumerate(lines):
        heading = line.group(1).lower()
        is_preferred = bool(re.search(r"preferred|nice[- ]to[- ]have|bonus|desired", heading))
        is_required = bool(re.search(r"required|must[- ]have|minimum qualifications", heading))
        if (kind == "preferred" and is_preferred) or (kind == "required" and is_required):
            end = lines[index + 1].start() if index + 1 < len(lines) else len(description)
            spans.append((line.end(), end))
    return spans


def _skills_in_spans(description: str, spans: list[tuple[int, int]]) -> set[str]:
    return {skill for start, end in spans for skill in _find_skills(description[start:end])}


def extract_required_skills(description: str) -> list[str]:
    """Extract skills in required sections, otherwise all unmarked skills."""
    all_skills = _find_skills(description)
    preferred = _skills_in_spans(description, _section_spans(description, "preferred"))
    required_spans = _section_spans(description, "required")
    if required_spans:
        required = _skills_in_spans(description, required_spans)
        # Skills mentioned elsewhere and not explicitly preferred are treated
        # as required only when a required section is absent for that skill.
        marked_anywhere = preferred | required
        required.update(skill for skill in all_skills if skill not in marked_anywhere)
        return [skill for skill in all_skills if skill in required]
    return [skill for skill in all_skills if skill not in preferred]


def extract_preferred_skills(description: str) -> list[str]:
    """Extract skills explicitly listed under preferred/bonus headings."""
    preferred = _skills_in_spans(description, _section_spans(description, "preferred"))
    return [skill for skill in _find_skills(description) if skill in preferred]


def analyze_job_description(description: str, job_title: str = "") -> dict[str, Any]:
    """Analyze a description and return title, skills, and source text."""
    required = extract_required_skills(description)
    preferred = extract_preferred_skills(description)
    return {
        "job_title": extract_job_title(description, job_title),
        "required_skills": required,
        "preferred_skills": preferred,
        "job_description": description,
        "total_detected_skills": len(set(required + preferred)),
    }
