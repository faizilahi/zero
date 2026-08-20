"""Parse PDF/DOCX/TXT/Markdown resumes into plain text. Strips PII."""

from __future__ import annotations

import re
from pathlib import Path

PII_PATTERNS = [
    re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I),
    re.compile(r"\b(?:\+?1[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)\d{3}[-.\s]?\d{4}\b"),
    re.compile(r"\b\d{1,5}\s+\w+(?:\s+\w+){0,4}\s+(?:st|street|ave|avenue|rd|road|dr|drive|ln|lane|blvd|way)\b", re.I),
    re.compile(r"\bssn\b[:\s]*\d{3}-?\d{2}-?\d{4}", re.I),
]


def _strip_pii(text: str) -> str:
    cleaned = text
    for pattern in PII_PATTERNS:
        cleaned = pattern.sub("[REDACTED]", cleaned)
    return cleaned


def _read_pdf(path: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages)


def _read_docx(path: Path) -> str:
    from docx import Document

    document = Document(str(path))
    return "\n".join(paragraph.text for paragraph in document.paragraphs)


def parse_resume(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(f"Resume not found: {path}")
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        text = _read_pdf(path)
    elif suffix in {".docx", ".doc"}:
        text = _read_docx(path)
    else:
        text = path.read_text(encoding="utf-8", errors="ignore")
    return _strip_pii(text).strip()


def find_resume(directory: Path) -> Path | None:
    if directory.is_file():
        return directory
    if not directory.exists():
        return None
    preferred = (".pdf", ".docx", ".md", ".txt")
    files = [p for p in directory.iterdir() if p.is_file() and p.suffix.lower() in preferred]
    if not files:
        return None
    files.sort(key=lambda p: (preferred.index(p.suffix.lower()), -p.stat().st_mtime))
    return files[0]
