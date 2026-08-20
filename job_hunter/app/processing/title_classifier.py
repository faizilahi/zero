"""Semantic-ish title classifier using keywords (no LLM required)."""

from __future__ import annotations

import re
from typing import Any

from rapidfuzz import fuzz

from app.models import RawJob, RoleCategory
from app.processing.normalizer import normalize_title


def classify_title(job: RawJob, titles_cfg: dict[str, Any], negative_cfg: dict[str, Any]) -> tuple[RoleCategory, int, list[str]]:
    title = job.title
    blob = f"{job.title} {job.department or ''} {job.description_text[:4000]}".lower()
    concerns: list[str] = []

    for pattern in negative_cfg.get("reject_title_patterns") or []:
        if re.search(rf"\b{re.escape(pattern)}\b", title.lower()):
            return RoleCategory.OTHER, 5, [f"Title looks irrelevant ({pattern})"]

    data_context = any(keyword in blob for keyword in (negative_cfg.get("data_context_keywords") or []))
    for pattern in negative_cfg.get("reject_unless_data_context") or []:
        if re.search(rf"\b{re.escape(pattern)}\b", title.lower()) and not data_context:
            return RoleCategory.OTHER, 15, [f"Generic {pattern} title without data-platform context"]

    best_ratio = 0
    for candidate in titles_cfg.get("highest_priority") or []:
        best_ratio = max(best_ratio, fuzz.token_set_ratio(normalize_title(title), normalize_title(candidate)))

    keyword_hits = 0
    for word in (titles_cfg.get("title_keywords") or {}).get("strong") or []:
        if word in blob:
            keyword_hits += 2
    for word in (titles_cfg.get("title_keywords") or {}).get("supporting") or []:
        if word in title.lower():
            keyword_hits += 1

    scores: dict[RoleCategory, int] = {}
    for name, keywords in (titles_cfg.get("categories") or {}).items():
        hits = sum(1 for keyword in keywords if keyword in blob)
        if hits:
            scores[RoleCategory(name)] = hits
    category = max(scores, key=scores.get) if scores else RoleCategory.OTHER
    relevance = min(100, int(best_ratio * 0.6 + keyword_hits * 8 + (max(scores.values()) if scores else 0) * 10))
    if relevance < 25 and data_context:
        relevance = 45
        concerns.append("Unusual title; kept because the description is data-platform oriented")
    return category, relevance, concerns
