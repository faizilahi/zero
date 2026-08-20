"""Markdown report writer."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from app.config import Settings
from app.models import ScoredJob


def _salary(job: ScoredJob) -> str:
    if job.salary_status != "disclosed":
        return "Not disclosed"
    if job.hourly_rate and job.salary_period == "hourly":
        extra = f" ({job.contract_type})" if job.contract_type else ""
        return f"${job.hourly_rate:.0f}/hr{extra}"
    if job.salary_min and job.salary_max and job.salary_min != job.salary_max:
        return f"${job.salary_min:,.0f}–${job.salary_max:,.0f}"
    if job.salary_mid:
        return f"${job.salary_mid:,.0f}"
    return job.salary_text or "Not disclosed"


def render_markdown(
    jobs: list[ScoredJob],
    settings: Settings,
    stats: dict,
    slot: str,
    now: datetime | None = None,
) -> str:
    tz = ZoneInfo(settings.schedule.timezone)
    when = (now or datetime.now(tz)).astimezone(tz)
    top = [job for job in jobs if job.fit_score >= settings.thresholds.minimum_fit_score][
        : settings.results.max_report_jobs
    ]
    lines = [
        "# Remote Job Report",
        "",
        f"**Date:** {when.strftime('%Y-%m-%d %H:%M %Z')}",
        f"**Run:** {slot}",
        f"**Candidate:** {settings.candidate.name}",
        f"**New jobs found:** {stats.get('jobs_new', 0)}",
        f"**Strong matches:** {sum(1 for j in top if j.fit_score >= settings.thresholds.notification_score)}",
        f"**Previously seen:** {stats.get('jobs_updated', 0)}",
        f"**Duplicates removed:** {stats.get('duplicates_removed', 0)}",
        f"**Fetched before filters:** {stats.get('jobs_fetched', 0)}",
        f"**After remote filter / scoring:** {stats.get('jobs_after_remote', len(jobs))}",
        "",
        "## Provider status",
        "",
    ]
    for name, info in (stats.get("provider_stats") or {}).items():
        error = f" — {info.get('error')}" if info.get("error") else ""
        lines.append(f"- `{name}`: {info.get('status')} ({info.get('jobs', 0)} jobs){error}")
    lines += ["", "## TOP OPPORTUNITIES", ""]
    if not top:
        lines.append("No qualifying remote U.S. roles were found in this run. Provider failures are listed above.")
        return "\n".join(lines) + "\n"
    for index, job in enumerate(top, start=1):
        posted = job.posted_at.strftime("%Y-%m-%d") if job.posted_at else "unknown"
        apply = job.preferred_apply_url or job.apply_url or job.source_url
        concerns = "; ".join(job.potential_concerns) if job.potential_concerns else "None noted"
        badge = " **URGENT**" if job.is_urgent else ""
        seen = "new" if job.is_new else "updated" if job.is_updated else "seen"
        lines += [
            f"### {index}. {job.title}{badge}",
            f"- Company: {job.company}",
            f"- Remote: {job.remote_type} (confidence {job.remote_confidence})",
            f"- Salary: {_salary(job)}",
            f"- Type: {job.employment_type}",
            f"- Posted: {posted} ({job.recency_bucket.value})",
            f"- Fit Score: {job.fit_score:.1f}/100 ({seen})",
            f"- Why Match: {job.why_good_fit}",
            f"- Matching Technologies: {', '.join(job.matching_skills) or 'n/a'}",
            f"- Missing/Weak Requirements: {', '.join(job.missing_skills) or 'n/a'}",
            f"- Potential concerns: {concerns}",
            f"- Application: {apply}",
            f"- Source: {job.source} ({', '.join(job.sources)})",
            "",
        ]
    return "\n".join(lines)


def write_markdown(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path
