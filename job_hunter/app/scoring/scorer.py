"""Job fit scoring (0-100) using deterministic weighted components."""

from __future__ import annotations

from app.config import Settings, load_named_yaml
from app.models import CandidateProfile, RawJob, RecencyBucket, ScoredJob
from app.processing.authorization import analyze_authorization
from app.processing.date_parser import is_fresh, recency_bucket, recency_score
from app.processing.deduplicator import fingerprint
from app.processing.employment import classify_employment
from app.processing.remote_filter import classify_remote
from app.processing.salary_parser import parse_job_salary
from app.processing.skill_extractor import extract_skills, skill_weights
from app.processing.title_classifier import classify_title
from app.scoring.compensation import compensation_score
from app.scoring.semantic_matcher import resume_similarity

WEIGHTS = {
    "technical": 30,
    "role": 20,
    "seniority": 10,
    "remote": 15,
    "resume": 10,
    "compensation": 5,
    "industry": 3,
    "recency": 5,
    "authorization": 2,
}


def _seniority_score(title: str, description: str, titles_cfg: dict, years: int) -> float:
    blob = f"{title} {description[:2500]}".lower()
    if any(token in blob for token in (titles_cfg.get("seniority_negative") or [])):
        return 15.0
    positives = titles_cfg.get("seniority_positive") or []
    if any(token in blob for token in positives):
        return 95.0
    if years >= 8:
        return 70.0
    return 55.0


def _industry_score(description: str, profile: CandidateProfile) -> float:
    blob = description.lower()
    hits = sum(1 for industry in profile.industries if industry in blob)
    if hits >= 2:
        return 100.0
    if hits == 1:
        return 75.0
    return 50.0


def _technical_score(job_skills: list[str], catalog: dict) -> tuple[float, list[str], list[str]]:
    weights = skill_weights(catalog)
    if not job_skills:
        return 20.0, [], ["Snowflake", "dbt", "Python", "SQL"]
    weighted = 0.0
    max_possible = 0.0
    matching = []
    for skill in job_skills:
        weight = weights.get(skill.lower(), 0.4)
        max_possible += weight
        weighted += weight
        matching.append(skill)
    # Candidate is assumed to have the catalog skills that appear on the resume.
    # Missing = job skills not in matching after we intersect later.
    raw = 100.0 * (weighted / max(max_possible, 0.01))
    bonus = 0.0
    joined = " ".join(s.lower() for s in job_skills)
    if "snowflake" in joined and "dbt" in joined and "python" in joined and "sql" in joined:
        bonus += 8
    if "fivetran" in joined or "hvr" in joined:
        bonus += 4
    if "airflow" in joined:
        bonus += 3
    if "cortex" in joined and ("rag" in joined or "agent" in joined or "langgraph" in joined):
        bonus += 10
    if "databricks" in joined and ("pyspark" in joined or "spark" in joined):
        bonus += 6
    return min(100.0, raw + bonus), matching, []


def score_job(job: RawJob, profile: CandidateProfile, settings: Settings) -> ScoredJob | None:
    titles_cfg = load_named_yaml("job_titles.yaml")
    negative_cfg = load_named_yaml("negative_filters.yaml")
    catalog = load_named_yaml("skills.yaml")

    remote_confidence, remote_type = classify_remote(job)
    if settings.search.remote_only and remote_confidence < settings.thresholds.remote_confidence:
        return None

    category, title_relevance, title_concerns = classify_title(job, titles_cfg, negative_cfg)
    if title_relevance < settings.thresholds.title_relevance:
        return None

    if not is_fresh(job.posted_at, settings.search.max_age_days):
        # Keep exceptional Cortex / Snowflake staff roles even if slightly older.
        blob = f"{job.title} {job.description_text[:2000]}".lower()
        exceptional = "cortex" in blob or ("staff" in blob and "snowflake" in blob)
        if not exceptional:
            return None

    salary = parse_job_salary(job)
    job_skills = extract_skills(f"{job.title}\n{job.description_text}", catalog)
    candidate_skill_set = {s.lower() for s in profile.skills}
    matching = [s for s in job_skills if s.lower() in candidate_skill_set]
    missing = [s for s in job_skills if s.lower() not in candidate_skill_set][:8]
    technical, _, _ = _technical_score(matching or job_skills, catalog)
    if matching:
        coverage = len(matching) / max(len(job_skills), 1)
        technical = min(100.0, technical * 0.5 + coverage * 100 * 0.5)
        joined = " ".join(s.lower() for s in matching)
        if "snowflake" in joined and "dbt" in joined:
            technical = min(100.0, technical + 8)

    role_score = min(100.0, title_relevance + (10 if category.value != "OTHER" else 0))
    seniority = _seniority_score(job.title, job.description_text, titles_cfg, profile.years_experience)
    resume = resume_similarity(job, profile, settings)
    industry = _industry_score(job.description_text, profile)
    bucket = recency_bucket(job.posted_at)
    recency = recency_score(bucket)
    citizenship, clearance, sponsorship, auth_score = analyze_authorization(job)
    employment = classify_employment(job)

    scored = ScoredJob(
        fingerprint=fingerprint(job.company, job.title, job.location),
        provider=job.provider,
        external_id=job.external_id,
        company=job.company,
        title=job.title,
        location=job.location,
        remote_type=remote_type,
        remote_confidence=remote_confidence,
        employment_type=employment,
        salary_min=salary.salary_min,
        salary_max=salary.salary_max,
        salary_mid=salary.salary_mid,
        salary_text=salary.salary_text,
        salary_status=salary.salary_status,
        salary_period=salary.salary_period,
        hourly_rate=salary.hourly_rate,
        contract_type=salary.contract_type,
        description=job.description_text,
        posted_at=job.posted_at,
        recency_bucket=bucket,
        source=job.provider,
        source_url=job.source_url,
        apply_url=job.apply_url,
        sources=[job.provider],
        source_urls=[job.source_url],
        preferred_apply_url=job.apply_url,
        role_category=category,
        title_relevance=title_relevance,
        matching_skills=matching[:16],
        missing_skills=missing,
        extracted_skills=job_skills[:24],
        technical_score=technical,
        role_score=role_score,
        seniority_score=seniority,
        resume_similarity=resume,
        industry_score=industry,
        recency_score=recency,
        authorization_score=auth_score,
        citizenship_requirement=citizenship,
        clearance_requirement=clearance,
        sponsorship_statement=sponsorship,
        potential_concerns=title_concerns,
    )
    scored.compensation_score = compensation_score(scored)
    fit = (
        technical * WEIGHTS["technical"]
        + role_score * WEIGHTS["role"]
        + seniority * WEIGHTS["seniority"]
        + remote_confidence * WEIGHTS["remote"]
        + resume * WEIGHTS["resume"]
        + scored.compensation_score * WEIGHTS["compensation"]
        + industry * WEIGHTS["industry"]
        + recency * WEIGHTS["recency"]
        + auth_score * WEIGHTS["authorization"]
    ) / 100.0
    scored.fit_score = round(min(100.0, fit), 2)
    scored.why_good_fit = _explain(scored)
    if citizenship:
        scored.potential_concerns.append("U.S. citizenship required")
    if clearance:
        scored.potential_concerns.append(f"Clearance: {clearance}")
    if remote_confidence < 90:
        scored.potential_concerns.append("Remote U.S. eligibility should be double-checked")
    scored.is_urgent = _is_urgent(scored, settings)
    return scored


def _explain(job: ScoredJob) -> str:
    skills = ", ".join(job.matching_skills[:8]) or "related data platform skills"
    salary = job.salary_text if job.salary_status == "disclosed" else "Not disclosed"
    return (
        f"Match: {job.fit_score:.0f}/100. Strong overlap with {skills}. "
        f"Remote: {job.remote_type} ({job.remote_confidence}). "
        f"Compensation: {salary}. Category: {job.role_category.value}."
    )


def _is_urgent(job: ScoredJob, settings: Settings) -> bool:
    if not settings.urgent.enabled:
        return False
    if job.fit_score < settings.urgent.min_fit_score:
        return False
    blob = f"{job.title} {job.description}".lower()
    reasons = [
        job.recency_bucket.value == "HOT",
        (job.salary_mid or 0) >= settings.urgent.min_salary,
        "cortex" in blob,
        ("principal" in blob or "staff" in blob or "lead" in blob) and "snowflake" in blob,
        "ai data engineer" in blob,
        job.contract_type == "C2C" and (job.hourly_rate or 0) >= settings.urgent.high_c2c_hourly,
        job.resume_similarity >= 88,
    ]
    return any(reasons)


def rank_jobs(jobs: list[ScoredJob]) -> list[ScoredJob]:
    return sorted(
        jobs,
        key=lambda job: (
            job.fit_score,
            job.salary_mid or -1,
            0 if job.recency_bucket == RecencyBucket.HOT else -1,
            job.recency_score,
        ),
        reverse=True,
    )
