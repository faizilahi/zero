"""Employment type detection."""

from __future__ import annotations

import re

from app.models import RawJob


def classify_employment(job: RawJob) -> str:
    blob = f"{job.employment_type or ''} {job.title} {job.description_text[:3000]}".lower()
    if re.search(r"\bc2c\b|corp[- ]to[- ]corp", blob):
        return "C2C"
    if re.search(r"contract[- ]to[- ]hire|\bc2h\b", blob):
        return "Contract-to-hire"
    if re.search(r"\bw2\b", blob) and re.search(r"contract", blob):
        return "W2 Contract"
    if re.search(r"\bcontract\b|\bcontractor\b", blob):
        return "Contract"
    if re.search(r"\bpermanent\b|\bfull[- ]time\b|\bfte\b", blob):
        return "Full-time"
    if job.employment_type:
        return job.employment_type
    return "unknown"
