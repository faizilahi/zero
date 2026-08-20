"""SQLite persistence helpers."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.models import ScoredJob
from app.storage.models import (
    ApplicationStatus,
    Base,
    CandidateProfileRow,
    Company,
    Job,
    JobRun,
    JobScore,
    JobSource,
    Notification,
)

_ENGINE: Engine | None = None
_SESSION: sessionmaker[Session] | None = None


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def get_engine(db_path: Path) -> Engine:
    global _ENGINE, _SESSION
    db_path.parent.mkdir(parents=True, exist_ok=True)
    url = f"sqlite:///{db_path}"
    if _ENGINE is None or str(_ENGINE.url) != url:
        _ENGINE = create_engine(url, echo=False, future=True)
        _SESSION = sessionmaker(_ENGINE, expire_on_commit=False)
    return _ENGINE


def init_db(db_path: Path) -> Engine:
    engine = get_engine(db_path)
    Base.metadata.create_all(engine)
    return engine


def session_scope(db_path: Path) -> Session:
    init_db(db_path)
    assert _SESSION is not None
    return _SESSION()


def start_run(session: Session, slot: str | None, dry_run: bool) -> JobRun:
    run = JobRun(slot=slot, dry_run=dry_run, status="running")
    session.add(run)
    session.commit()
    session.refresh(run)
    return run


def finish_run(session: Session, run: JobRun, **kwargs: object) -> None:
    for key, value in kwargs.items():
        setattr(run, key, value)
    run.finished_at = _utcnow()
    session.commit()


def _normalize_company(name: str) -> str:
    return " ".join(name.lower().split())


def upsert_company(session: Session, name: str, source: str) -> Company:
    normalized = _normalize_company(name)
    company = session.scalar(select(Company).where(Company.normalized_name == normalized))
    if company is None:
        company = Company(name=name, normalized_name=normalized, source=source)
        session.add(company)
        session.flush()
    else:
        company.last_seen_at = _utcnow()
    return company


def _job_from_scored(scored: ScoredJob, company_id: int | None) -> Job:
    return Job(
        fingerprint=scored.fingerprint,
        external_id=scored.external_id,
        provider=scored.provider,
        company_id=company_id,
        company=scored.company,
        title=scored.title,
        location=scored.location,
        remote_type=scored.remote_type,
        remote_confidence=scored.remote_confidence,
        employment_type=scored.employment_type,
        salary_min=scored.salary_min,
        salary_max=scored.salary_max,
        salary_mid=scored.salary_mid,
        salary_text=scored.salary_text,
        salary_status=scored.salary_status,
        salary_period=scored.salary_period,
        hourly_rate=scored.hourly_rate,
        contract_type=scored.contract_type,
        description=scored.description,
        posted_at=scored.posted_at.replace(tzinfo=None) if scored.posted_at else None,
        source=scored.source,
        source_url=scored.source_url,
        apply_url=scored.apply_url,
        preferred_apply_url=scored.preferred_apply_url or scored.apply_url,
        fit_score=scored.fit_score,
        technical_score=scored.technical_score,
        seniority_score=scored.seniority_score,
        resume_similarity=scored.resume_similarity,
        matching_skills=scored.matching_skills,
        missing_skills=scored.missing_skills,
        why_match=scored.why_good_fit,
        potential_concerns=scored.potential_concerns,
        citizenship_requirement=scored.citizenship_requirement,
        clearance_requirement=scored.clearance_requirement,
        sponsorship_statement=scored.sponsorship_statement,
        role_category=scored.role_category.value,
        recency_bucket=scored.recency_bucket.value,
        status=scored.status.value,
        is_urgent=scored.is_urgent,
        is_test_data=scored.is_test_data,
        extra={"sources": scored.sources, "source_urls": scored.source_urls},
    )


def persist_jobs(session: Session, run: JobRun, jobs: list[ScoredJob]) -> tuple[int, int]:
    inserted = 0
    updated = 0
    now = _utcnow()
    for scored in jobs:
        company = upsert_company(session, scored.company, scored.provider)
        existing = session.scalar(select(Job).where(Job.fingerprint == scored.fingerprint))
        if existing is None:
            existing = session.scalar(
                select(Job).where(
                    Job.provider == scored.provider,
                    Job.external_id == scored.external_id,
                )
            )
        if existing is None:
            row = _job_from_scored(scored, company.id)
            session.add(row)
            session.flush()
            scored.is_new = True
            inserted += 1
            job_id = row.id
        else:
            material_change = False
            if scored.description and existing.description and scored.description != existing.description:
                if abs(len(scored.description) - len(existing.description)) > 80:
                    material_change = True
            salary_change = (
                scored.salary_min != existing.salary_min or scored.salary_max != existing.salary_max
            )
            existing.last_seen_at = now
            existing.updated_at = now
            existing.fit_score = scored.fit_score
            existing.technical_score = scored.technical_score
            existing.seniority_score = scored.seniority_score
            existing.resume_similarity = scored.resume_similarity
            existing.matching_skills = scored.matching_skills
            existing.missing_skills = scored.missing_skills
            existing.why_match = scored.why_good_fit
            existing.potential_concerns = scored.potential_concerns
            existing.remote_confidence = scored.remote_confidence
            existing.apply_url = scored.preferred_apply_url or scored.apply_url or existing.apply_url
            existing.preferred_apply_url = scored.preferred_apply_url or existing.preferred_apply_url
            if scored.salary_min is not None:
                existing.salary_min = scored.salary_min
                existing.salary_max = scored.salary_max
                existing.salary_mid = scored.salary_mid
                existing.salary_text = scored.salary_text
                existing.salary_status = scored.salary_status
            if scored.description:
                existing.description = scored.description
            existing.is_urgent = scored.is_urgent
            scored.is_new = False
            scored.is_updated = material_change or salary_change
            scored.status = existing.status  # type: ignore[assignment]
            updated += 1
            job_id = existing.id

        source_exists = session.scalar(
            select(JobSource).where(
                JobSource.job_id == job_id,
                JobSource.provider == scored.provider,
                JobSource.external_id == scored.external_id,
            )
        )
        if source_exists is None:
            session.add(
                JobSource(
                    job_id=job_id,
                    provider=scored.provider,
                    external_id=scored.external_id,
                    source_url=scored.source_url,
                    apply_url=scored.apply_url,
                )
            )
        else:
            source_exists.last_seen_at = now

        session.add(
            JobScore(
                job_id=job_id,
                run_id=run.id,
                fit_score=scored.fit_score,
                technical_score=scored.technical_score,
                role_score=scored.role_score,
                seniority_score=scored.seniority_score,
                remote_confidence=scored.remote_confidence,
                resume_similarity=scored.resume_similarity,
                compensation_score=scored.compensation_score,
            )
        )
        app_row = session.scalar(select(ApplicationStatus).where(ApplicationStatus.job_id == job_id))
        if app_row is None:
            session.add(ApplicationStatus(job_id=job_id, status="NEW"))
    session.commit()
    return inserted, updated


def record_notification(
    session: Session,
    run_id: int | None,
    channel: str,
    subject: str | None,
    body: str,
    job_ids: list[int] | None,
    urgent: bool,
    status: str,
    error: str | None = None,
) -> None:
    session.add(
        Notification(
            run_id=run_id,
            channel=channel,
            subject=subject,
            body=body,
            job_ids=job_ids,
            urgent=urgent,
            status=status,
            error=error,
        )
    )
    session.commit()


def save_candidate_profile(session: Session, name: str, payload: dict) -> None:
    session.add(CandidateProfileRow(name=name, payload=payload))
    session.commit()


def previously_notified_fingerprints(session: Session) -> set[str]:
    jobs = session.scalars(select(Job).where(Job.status.notin_(["EXPIRED"]))).all()
    return {job.fingerprint for job in jobs}


def get_job_by_id(session: Session, job_id: int) -> Job | None:
    return session.get(Job, job_id)


def set_job_status(session: Session, job_id: int, status: str) -> None:
    job = session.get(Job, job_id)
    if job is None:
        return
    job.status = status
    app_row = session.scalar(select(ApplicationStatus).where(ApplicationStatus.job_id == job_id))
    if app_row:
        app_row.status = status
        if status == "APPLIED":
            app_row.applied_at = _utcnow()
    session.commit()
