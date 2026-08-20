"""Classify whether a job is genuinely remote and U.S.-eligible."""

from __future__ import annotations

import re

from app.models import RawJob

US_HINTS = [
    r"\bunited states\b",
    r"\bu\.?s\.?a?\.?\b",
    r"\bus-based\b",
    r"\bus remote\b",
    r"\bremote us\b",
    r"\bremote - us\b",
    r"\bremote, us\b",
    r"\bnationwide\b",
    r"\banywhere in the u\.?s",
    r"\bwork from (home|anywhere) in the u",
    r"\bnew jersey\b",
    r"\bnj\b",
    r"\bpennsylvania\b",
    r"\bnew york\b",
    r"\beast coast\b",
    r"\bestern time\b",
    r"\bet\b",
]

REMOTE_HINTS = [
    r"\bremote\b",
    r"\bwork from home\b",
    r"\bwfh\b",
    r"\bdistributed\b",
    r"\bremote-first\b",
    r"\bfully remote\b",
    r"\b100%\s*remote\b",
]

HYBRID_ONSITE = [
    r"\bhybrid\b",
    r"\bon-?site\b",
    r"\bin office\b",
    r"\bin-office\b",
    r"\bmust (be|work) (in|from) (the )?office\b",
    r"\bcommute\b",
    r"\brelo(?:cation)? (required|assistance)\b",
    r"\bmust (be )?located in\b",
    r"\bdays? (a|per) week in (the )?office\b",
]

NON_US = [
    r"\bcanada only\b",
    r"\bindia only\b",
    r"\blatam\b",
    r"\blatin america\b",
    r"\beurope only\b",
    r"\buk only\b",
    r"\bemel?a only\b",
    r"\bphilippines\b",
    r"\bpoland only\b",
    r"\bremote -? canada\b",
    r"\bremote, canada\b",
    r"\bremote -? uk\b",
    r"\bremote -? europe\b",
    r"\bremote -? india\b",
]


def _search_any(patterns: list[str], text: str) -> bool:
    return any(re.search(pattern, text, re.I) for pattern in patterns)


def classify_remote(job: RawJob) -> tuple[int, str]:
    blob = " ".join(
        [
            job.title,
            job.location,
            job.workplace_type or "",
            job.description_text[:8000],
        ]
    ).lower()
    workplace = (job.workplace_type or "").lower()

    if job.is_remote_flag is False or _search_any(HYBRID_ONSITE, blob):
        if "remote" not in blob and workplace in {"hybrid", "onsite", "on-site", "office"}:
            return 0, "on-site/hybrid"
        if _search_any(HYBRID_ONSITE, blob) and not _search_any([r"\bfully remote\b", r"\b100%\s*remote\b"], blob):
            return 0, "hybrid/on-site"

    if _search_any(NON_US, blob):
        return 0, "remote-non-us"

    us = _search_any(US_HINTS, blob) or "united states" in (job.location or "").lower()
    remote = (
        job.is_remote_flag is True
        or workplace in {"remote", "remote-first"}
        or _search_any(REMOTE_HINTS, blob)
    )

    if remote and us:
        if re.search(r"remote[^\n]{0,40}united states|united states[^\n]{0,40}remote|us remote|remote us", blob):
            return 100, "remote-us"
        if re.search(r"limited to|must reside in|only (the )?following states|specific states", blob):
            return 70, "remote-us-states"
        return 90, "remote-us-eligible"
    if remote and not us:
        if re.search(r"worldwide|global remote|anywhere in the world", blob):
            return 40, "remote-global-unclear"
        return 30, "remote-unclear-geo"
    if us and not remote:
        return 20, "us-not-clearly-remote"
    return 30, "unclear"
