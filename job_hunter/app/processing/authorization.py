"""Work authorization, citizenship, and clearance flags."""

from __future__ import annotations

import re

from app.models import RawJob


def analyze_authorization(job: RawJob) -> tuple[bool, str | None, str | None, float]:
    blob = f"{job.title} {job.description_text[:8000]}".lower()
    citizenship = bool(
        re.search(r"u\.?s\.? citizen|united states citizen|must be a citizen", blob)
    )
    clearance = None
    for label, pattern in [
        ("TS/SCI", r"ts/?sci"),
        ("Top Secret", r"top secret"),
        ("Secret", r"\bsecret clearance\b|\bactive secret\b"),
        ("Clearance", r"security clearance|government suitability"),
    ]:
        if re.search(pattern, blob):
            clearance = label
            break
    sponsorship = None
    score = 100.0
    if re.search(r"no sponsorship|without sponsorship|not able to sponsor|cannot sponsor", blob):
        sponsorship = "No sponsorship offered (acceptable — candidate does not need sponsorship)"
        score = 100.0
    elif re.search(r"will sponsor|sponsorship available|h-1b", blob):
        sponsorship = "Sponsorship mentioned (not required by candidate)"
        score = 90.0
    if citizenship:
        score = min(score, 55.0)
    if clearance:
        score = min(score, 50.0)
    return citizenship, clearance, sponsorship, score
