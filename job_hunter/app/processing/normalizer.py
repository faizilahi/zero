"""HTML cleanup and text helpers."""

from __future__ import annotations

import html
import re
from datetime import datetime, timezone

from bs4 import BeautifulSoup

from app.models import RawJob

WHITESPACE = re.compile(r"\s+")


def html_to_text(value: str | None) -> str:
    if not value:
        return ""
    decoded = html.unescape(html.unescape(value))
    soup = BeautifulSoup(decoded, "lxml")
    text = soup.get_text(" ", strip=True)
    return WHITESPACE.sub(" ", text).strip()


def normalize_whitespace(value: str | None) -> str:
    return WHITESPACE.sub(" ", (value or "")).strip()


def normalize_company(name: str) -> str:
    cleaned = name.lower()
    for suffix in (
        " inc.",
        " inc",
        " llc",
        " ltd",
        " corp.",
        " corp",
        " co.",
        " company",
        " technologies",
        " technology",
        " labs",
        " lab",
    ):
        if cleaned.endswith(suffix):
            cleaned = cleaned[: -len(suffix)]
    return normalize_whitespace(cleaned)


def normalize_title(title: str) -> str:
    cleaned = title.lower()
    cleaned = re.sub(r"\(.*?\)", " ", cleaned)
    cleaned = re.sub(r"[^a-z0-9+\s]", " ", cleaned)
    return normalize_whitespace(cleaned)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def normalize_job(job: RawJob) -> RawJob:
    text = job.description_text or html_to_text(job.description_html)
    job.description_text = text
    job.title = normalize_whitespace(job.title)
    job.company = normalize_whitespace(job.company)
    job.location = normalize_whitespace(job.location)
    job.apply_url = job.apply_url or job.source_url
    return job
