"""Compensation attractiveness — never invents pay."""

from __future__ import annotations

from app.models import ScoredJob


def compensation_score(job: ScoredJob) -> float:
    if job.salary_status != "disclosed" or job.salary_mid is None:
        return 50.0
    mid = job.salary_mid
    if job.contract_type == "C2C" and job.hourly_rate:
        if job.hourly_rate >= 110:
            return 100.0
        if job.hourly_rate >= 90:
            return 90.0
        if job.hourly_rate >= 75:
            return 75.0
        return 60.0
    if mid >= 220_000:
        return 100.0
    if mid >= 180_000:
        return 90.0
    if mid >= 150_000:
        return 75.0
    if mid >= 120_000:
        return 60.0
    if mid >= 90_000:
        return 40.0
    return 25.0
