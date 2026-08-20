"""Optional semantic matching. Falls back to keyword overlap when no LLM is configured."""

from __future__ import annotations

from rapidfuzz import fuzz

from app.config import Settings
from app.models import CandidateProfile, RawJob


def resume_similarity(job: RawJob, profile: CandidateProfile, settings: Settings) -> float:
    """Deterministic similarity. LLM enrichment is optional and additive elsewhere."""
    job_blob = f"{job.title}\n{job.description_text[:6000]}"
    resume_blob = profile.experience_text[:8000]
    if not job_blob.strip() or not resume_blob.strip():
        return 0.0
    token = fuzz.token_set_ratio(job_blob, resume_blob)
    partial = fuzz.partial_ratio(job.title.lower(), " ".join(profile.titles).lower())
    skill_hits = sum(1 for skill in profile.skills if skill.lower() in job_blob.lower())
    skill_ratio = (skill_hits / max(len(profile.skills), 1)) * 100
    _ = settings  # reserved for future embedding providers
    return min(100.0, token * 0.45 + partial * 0.2 + skill_ratio * 0.35)


class SemanticMatcher:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.enabled = settings.llm.enabled and settings.llm.provider not in {"", "none"}

    def similarity(self, job: RawJob, profile: CandidateProfile) -> float:
        return resume_similarity(job, profile, self.settings)
