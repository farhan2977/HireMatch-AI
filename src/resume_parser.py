"""Extract plain text and a few basic fields from a resume PDF."""

import re
from typing import Any

import fitz


# This starter list is intentionally small and easy to extend as you learn.
SKILLS = [
    "Python",
    "Java",
    "JavaScript",
    "SQL",
    "Machine Learning",
    "Data Analysis",
    "Pandas",
    "Scikit-learn",
    "Excel",
    "Communication",
    "Project Management",
    "Git",
    "AWS",
]

EMAIL_PATTERN = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.IGNORECASE)
# Accepts common international punctuation and separators; this is a simple
# candidate finder, not a phone-number validator.
PHONE_PATTERN = re.compile(r"(?<!\w)(?:\+?\d[\d().\s-]{7,}\d)(?!\w)")


MAX_PDF_BYTES = 5 * 1024 * 1024  # 5 MB hard cap
PDF_MAGIC_HEADER = b"%PDF-"
MAX_PDF_PAGES = 15
MAX_EXTRACTED_CHARS = 50_000


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Return text extracted from PDF bytes.

    Enforces size, magic-byte, page-count, and extracted-character limits.
    Raises ValueError for data that is not a readable PDF, exceeds limits, or
    has no selectable text. Scanned image-only PDFs need OCR, which is outside
    this milestone.
    """
    if not pdf_bytes:
        raise ValueError("The uploaded PDF is empty.")
    if len(pdf_bytes) > MAX_PDF_BYTES:
        raise ValueError("The uploaded PDF exceeds the 5 MB size limit.")
    if not pdf_bytes.startswith(PDF_MAGIC_HEADER):
        raise ValueError("This file could not be read as a valid PDF.")

    try:
        with fitz.open(stream=pdf_bytes, filetype="pdf") as document:
            if document.page_count > MAX_PDF_PAGES:
                raise ValueError(
                    f"The uploaded PDF exceeds the maximum limit of {MAX_PDF_PAGES} pages."
                )
            chunks: list[str] = []
            total_len = 0
            for page in document:
                page_text = page.get_text("text")
                if not page_text:
                    continue
                remaining = MAX_EXTRACTED_CHARS - total_len
                if remaining <= 0:
                    break
                if len(page_text) > remaining:
                    chunks.append(page_text[:remaining])
                    break
                chunks.append(page_text)
                total_len += len(page_text) + 1
    except ValueError:
        raise
    except (fitz.FileDataError, fitz.EmptyFileError, RuntimeError) as error:
        raise ValueError("This file could not be read as a valid PDF.") from error

    text = "\n".join(chunks).strip()[:MAX_EXTRACTED_CHARS]
    if not text:
        raise ValueError(
            "No selectable text was found. This may be a scanned PDF; OCR is not included yet."
        )
    return text


def parse_resume(pdf_bytes: bytes) -> dict[str, Any]:
    """Extract text and detect an email, phone number, and listed skills."""
    text = extract_text_from_pdf(pdf_bytes)
    email_match = EMAIL_PATTERN.search(text)
    phone_match = PHONE_PATTERN.search(text)

    # Match skills without regard to letter case and avoid matching a skill
    # inside a longer word (for example, "Java" inside "JavaScript").
    found_skills = []
    for skill in SKILLS:
        pattern = re.compile(r"(?<!\w)" + re.escape(skill) + r"(?!\w)", re.IGNORECASE)
        if pattern.search(text):
            found_skills.append(skill)

    return {
        "text": text,
        "email": email_match.group(0) if email_match else None,
        "phone": phone_match.group(0).strip() if phone_match else None,
        "skills": found_skills,
    }
