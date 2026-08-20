"""Canonical fingerprints and merge of duplicate jobs across sources."""

from __future__ import annotations

import hashlib
import re
from urllib.parse import urlparse

from rapidfuzz import fuzz

from app.models import ScoredJob
from app.processing.normalizer import normalize_company, normalize_title

AGGREGATOR_HOSTS = {
    "linkedin.com",
    "www.linkedin.com",
    "indeed.com",
    "www.indeed.com",
    "ziprecruiter.com",
    "www.ziprecruiter.com",
    "dice.com",
    "www.dice.com",
    "builtin.com",
    "www.builtin.com",
    "remoteok.com",
    "remotive.com",
    "jobicy.com",
}


def fingerprint(company: str, title: str, location: str = "", job_id: str = "") -> str:
    key = "|".join(
        [
            normalize_company(company),
            normalize_title(title),
            re.sub(r"\bremote\b", "", location.lower()).strip(),
            (job_id or "").lower(),
        ]
    )
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:32]


def description_fingerprint(text: str) -> str:
    compact = re.sub(r"\W+", " ", (text or "").lower()).strip()[:1500]
    return hashlib.sha256(compact.encode("utf-8")).hexdigest()[:24]


def _score_apply_url(url: str | None) -> int:
    if not url:
        return 0
    host = urlparse(url).netloc.lower()
    if any(host.endswith(agg) for agg in AGGREGATOR_HOSTS):
        return 10
    if "greenhouse.io" in host or "lever.co" in host or "ashbyhq.com" in host:
        return 80
    if "smartrecruiters.com" in host:
        return 70
    return 90


def _same_job(left: ScoredJob, right: ScoredJob) -> bool:
    if left.fingerprint == right.fingerprint:
        return True
    company_close = fuzz.ratio(normalize_company(left.company), normalize_company(right.company)) >= 90
    title_close = fuzz.token_set_ratio(normalize_title(left.title), normalize_title(right.title)) >= 92
    if company_close and title_close:
        if left.external_id and left.external_id == right.external_id:
            return True
        if left.description and right.description:
            if fuzz.ratio(left.description[:1500], right.description[:1500]) >= 88:
                return True
    return False


def merge_jobs(jobs: list[ScoredJob]) -> tuple[list[ScoredJob], int]:
    unique: list[ScoredJob] = []
    removed = 0
    for job in jobs:
        match = next((existing for existing in unique if _same_job(existing, job)), None)
        if match is None:
            unique.append(job)
            continue
        removed += 1
        match.sources = list(dict.fromkeys(match.sources + job.sources + [job.provider]))
        match.source_urls = list(dict.fromkeys(match.source_urls + job.source_urls + [job.source_url]))
        current_apply = match.preferred_apply_url or match.apply_url
        incoming_apply = job.preferred_apply_url or job.apply_url
        if _score_apply_url(incoming_apply) > _score_apply_url(current_apply):
            match.preferred_apply_url = incoming_apply
            match.apply_url = incoming_apply
            match.source_url = job.source_url
            match.provider = job.provider
        elif not match.preferred_apply_url:
            match.preferred_apply_url = current_apply
        if not match.salary_min and job.salary_min:
            match.salary_min = job.salary_min
            match.salary_max = job.salary_max
            match.salary_mid = job.salary_mid
            match.salary_text = job.salary_text
            match.salary_status = job.salary_status
        if job.remote_confidence > match.remote_confidence:
            match.remote_confidence = job.remote_confidence
            match.remote_type = job.remote_type
        if len(job.description) > len(match.description):
            match.description = job.description
    return unique, removed
