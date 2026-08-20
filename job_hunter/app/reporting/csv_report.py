"""CSV / Excel-compatible CSV export."""

from __future__ import annotations

import csv
from pathlib import Path

from app.models import ScoredJob

COLUMNS = [
    "fit_score",
    "title",
    "company",
    "remote_type",
    "remote_confidence",
    "employment_type",
    "salary_status",
    "salary_min",
    "salary_max",
    "salary_text",
    "posted_at",
    "recency_bucket",
    "matching_skills",
    "missing_skills",
    "why_good_fit",
    "apply_url",
    "source",
    "is_new",
    "is_urgent",
]


def write_csv(path: Path, jobs: list[ScoredJob]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        for job in jobs:
            writer.writerow(
                {
                    "fit_score": job.fit_score,
                    "title": job.title,
                    "company": job.company,
                    "remote_type": job.remote_type,
                    "remote_confidence": job.remote_confidence,
                    "employment_type": job.employment_type,
                    "salary_status": job.salary_status,
                    "salary_min": job.salary_min or "",
                    "salary_max": job.salary_max or "",
                    "salary_text": job.salary_text or "Not disclosed",
                    "posted_at": job.posted_at.isoformat() if job.posted_at else "",
                    "recency_bucket": job.recency_bucket.value,
                    "matching_skills": "; ".join(job.matching_skills),
                    "missing_skills": "; ".join(job.missing_skills),
                    "why_good_fit": job.why_good_fit,
                    "apply_url": job.preferred_apply_url or job.apply_url or job.source_url,
                    "source": job.source,
                    "is_new": job.is_new,
                    "is_urgent": job.is_urgent,
                }
            )
    return path
