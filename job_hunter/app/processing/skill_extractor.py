"""Keyword and alias skill extraction."""

from __future__ import annotations

import re
from typing import Any

from rapidfuzz import fuzz


def flatten_skill_catalog(catalog: dict[str, Any]) -> list[str]:
    skills: list[str] = []
    for key in ("tier_1", "tier_2", "tier_3", "legacy_modernization"):
        bucket = catalog.get(key) or {}
        skills.extend(bucket.get("skills") or [])
    # longest first so "Snowflake Cortex AI" wins over "Snowflake"
    unique: list[str] = []
    seen: set[str] = set()
    for skill in sorted(skills, key=len, reverse=True):
        lower = skill.lower()
        if lower not in seen:
            seen.add(lower)
            unique.append(skill)
    return unique


def skill_weights(catalog: dict[str, Any]) -> dict[str, float]:
    weights: dict[str, float] = {}
    for key in ("tier_1", "tier_2", "tier_3", "legacy_modernization"):
        bucket = catalog.get(key) or {}
        weight = float(bucket.get("weight") or 0.5)
        for skill in bucket.get("skills") or []:
            weights[skill.lower()] = weight
    return weights


def canonicalize(term: str, aliases: dict[str, str]) -> str:
    return aliases.get(term.lower(), term)


def extract_skills(text: str, catalog: dict[str, Any]) -> list[str]:
    aliases = {str(k).lower(): str(v) for k, v in (catalog.get("aliases") or {}).items()}
    skills = flatten_skill_catalog(catalog)
    blob = f" {text.lower()} "
    found: list[str] = []
    for skill in skills:
        canonical = canonicalize(skill, aliases)
        pattern = r"(?<![a-z0-9])" + re.escape(skill.lower()) + r"(?![a-z0-9])"
        if re.search(pattern, blob):
            if canonical not in found:
                found.append(canonical)
    return found


def fuzzy_skill_overlap(job_text: str, candidate_skills: list[str]) -> list[str]:
    blob = job_text.lower()
    matched: list[str] = []
    for skill in candidate_skills:
        if skill.lower() in blob or fuzz.partial_ratio(skill.lower(), blob[:5000]) >= 90:
            matched.append(skill)
    return matched
