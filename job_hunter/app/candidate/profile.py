"""Build a structured candidate profile from resume text + skill catalogs."""

from __future__ import annotations

import json
from pathlib import Path

from app.config import Settings, load_named_yaml
from app.models import CandidateProfile
from app.processing.skill_extractor import extract_skills, flatten_skill_catalog

INDUSTRY_KEYWORDS = [
    "healthcare",
    "pharma",
    "life sciences",
    "insurance",
    "financial",
    "retail",
    "grocery",
    "industrial",
    "manufacturing",
    "technology",
    "consulting",
]

CERT_HINTS = [
    "snowflake",
    "matillion",
    "ibm",
    "hackerrank",
    "aws",
    "dbt",
    "databricks",
    "google",
    "azure",
]


def _collect_group(skills: list[str], needles: list[str]) -> list[str]:
    found: list[str] = []
    lower_skills = [s.lower() for s in skills]
    for needle in needles:
        for skill, lower in zip(skills, lower_skills, strict=True):
            if needle in lower and skill not in found:
                found.append(skill)
    return found


def build_profile(resume_text: str, settings: Settings) -> CandidateProfile:
    catalog = load_named_yaml("skills.yaml")
    titles_cfg = load_named_yaml("job_titles.yaml")
    extracted = extract_skills(resume_text, catalog)
    all_skills = flatten_skill_catalog(catalog)
    matched = [skill for skill in all_skills if skill.lower() in {s.lower() for s in extracted}]
    lower_resume = resume_text.lower()
    industries = [item for item in INDUSTRY_KEYWORDS if item in lower_resume]
    certs = []
    for line in resume_text.splitlines():
        if any(hint in line.lower() for hint in CERT_HINTS) and any(
            word in line.lower() for word in ("certif", "academy", "essentials", "badge")
        ):
            certs.append(line.strip())
    titles = [t for t in titles_cfg.get("highest_priority", []) if t.lower() in lower_resume]
    if not titles:
        titles = [
            "AI Data Engineer",
            "Analytics Engineer",
            "Data Warehouse Engineer",
            "Data Platform Engineer",
        ]
    return CandidateProfile(
        name=settings.candidate.name,
        years_experience=settings.candidate.years_experience,
        titles=titles[:12],
        skills=matched or extracted,
        clouds=_collect_group(matched, ["aws", "gcp", "google", "azure", "fabric"]),
        databases=_collect_group(
            matched,
            ["postgres", "mysql", "sql server", "oracle", "mongodb", "cassandra", "db2"],
        ),
        warehouses=_collect_group(
            matched,
            ["snowflake", "bigquery", "redshift", "synapse", "databricks", "fabric", "duckdb"],
        ),
        ai_technologies=_collect_group(
            matched,
            ["cortex", "rag", "lang", "llm", "genai", "pytorch", "mlflow", "vertex"],
        ),
        integration_technologies=_collect_group(
            matched,
            ["fivetran", "hvr", "airbyte", "boomi", "rivery", "matillion", "informatica", "ssis"],
        ),
        orchestration_technologies=_collect_group(
            matched,
            ["airflow", "prefect", "dagster", "composer", "step functions"],
        ),
        industries=industries,
        certifications=certs[:12],
        work_authorization=settings.candidate.work_authorization,
        location=settings.candidate.location,
        seniority=settings.candidate.seniority_targets,
        experience_text=resume_text[:20000],
        source_resume=str(settings.candidate.resume_path),
    )


def save_profile(profile: CandidateProfile, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(profile.model_dump_json(indent=2), encoding="utf-8")


def load_or_build_profile(settings: Settings, resume_text: str | None = None) -> CandidateProfile:
    path = settings.profile_path
    if path.exists() and resume_text is None:
        return CandidateProfile.model_validate(json.loads(path.read_text(encoding="utf-8")))
    if resume_text is None:
        from app.candidate.resume_parser import parse_resume

        resume_text = parse_resume(settings.resume_path)
    profile = build_profile(resume_text, settings)
    save_profile(profile, path)
    return profile
