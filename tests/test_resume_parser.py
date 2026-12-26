"""Tests for PDF text extraction and basic resume field detection."""

import fitz
import pytest

from src.resume_parser import extract_text_from_pdf, parse_resume


def make_pdf(text: str) -> bytes:
    """Create a small in-memory PDF for predictable parser tests."""
    document = fitz.open()
    page = document.new_page()
    if text:
        page.insert_text((72, 72), text)
    pdf_bytes = document.tobytes()
    document.close()
    return pdf_bytes


def test_extract_text_from_pdf_returns_page_text():
    assert "Hello from a resume" in extract_text_from_pdf(make_pdf("Hello from a resume"))


def test_parse_resume_detects_email_phone_and_skills():
    result = parse_resume(
        make_pdf("Email: alex@example.com\nPhone: +1 555 123 4567\nPython, SQL and Pandas")
    )

    assert result["email"] == "alex@example.com"
    assert result["phone"] == "+1 555 123 4567"
    assert result["skills"] == ["Python", "SQL", "Pandas"]
    assert "alex@example.com" in result["text"]


def test_invalid_pdf_has_clear_error():
    with pytest.raises(ValueError, match="valid PDF"):
        extract_text_from_pdf(b"not a PDF")


def test_empty_or_scanned_pdf_has_clear_error():
    with pytest.raises(ValueError, match="No selectable text"):
        extract_text_from_pdf(make_pdf(""))


def test_empty_bytes_has_clear_error():
    with pytest.raises(ValueError, match="empty"):
        extract_text_from_pdf(b"")
