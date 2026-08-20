"""End-to-end search/report/notify pipeline."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from app.candidate.profile import load_or_build_profile
from app.candidate.resume_parser import parse_resume
from app.config import Settings
from app.logging import get_logger
from app.models import ScoredJob
from app.notifications.dispatcher import dispatch, select_notification_jobs
from app.processing.deduplicator import merge_jobs
from app.processing.normalizer import normalize_job
from app.providers.registry import fetch_all
from app.reporting.csv_report import write_csv
from app.reporting.html_report import write_html
from app.reporting.json_report import write_json
from app.reporting.markdown_report import render_markdown, write_markdown
from app.scoring.scorer import rank_jobs, score_job
from app.storage.database import finish_run, init_db, persist_jobs, session_scope, start_run

log = get_logger("pipeline")


def current_slot(settings: Settings, now: datetime | None = None) -> str:
    tz = ZoneInfo(settings.schedule.timezone)
    when = (now or datetime.now(tz)).astimezone(tz)
    morning_h, morning_m = [int(part) for part in settings.schedule.morning.split(":")]
    evening_h, evening_m = [int(part) for part in settings.schedule.evening.split(":")]
    morning = when.replace(hour=morning_h, minute=morning_m, second=0, microsecond=0)
    midday = morning.replace(hour=12, minute=0)
    evening = when.replace(hour=evening_h, minute=evening_m, second=0, microsecond=0)
    if abs((when - morning).total_seconds()) <= abs((when - evening).total_seconds()) and when < midday:
        return "morning"
    if when.hour < 12:
        return "morning"
    return "evening"


def report_stem(settings: Settings, slot: str, now: datetime | None = None) -> str:
    tz = ZoneInfo(settings.schedule.timezone)
    when = (now or datetime.now(tz)).astimezone(tz)
    return f"{when.strftime('%Y-%m-%d')}_{slot}"


def run_search(
    settings: Settings,
    source: str | None = None,
    dry_run: bool = False,
    notify: bool = True,
    slot: str | None = None,
) -> dict:
    slot = slot or current_slot(settings)
    init_db(settings.db_path)
    resume_text = parse_resume(settings.resume_path)
    profile = load_or_build_profile(settings, resume_text)
    log.info("search_start", slot=slot, dry_run=dry_run, source=source)

    raw_jobs, provider_stats = fetch_all(settings, only=source)
    log.info("jobs_fetched", count=len(raw_jobs))

    scored: list[ScoredJob] = []
    for raw in raw_jobs:
        try:
            normalized = normalize_job(raw)
            result = score_job(normalized, profile, settings)
            if result is not None:
                scored.append(result)
        except Exception as exc:  # noqa: BLE001
            log.warning("score_failed", title=raw.title, company=raw.company, error=str(exc))

    after_remote = len(scored)
    unique, duplicates = merge_jobs(scored)
    ranked = rank_jobs(unique)

    stats = {
        "jobs_fetched": len(raw_jobs),
        "jobs_after_remote": after_remote,
        "duplicates_removed": duplicates,
        "jobs_new": 0,
        "jobs_updated": 0,
        "provider_stats": provider_stats,
        "dry_run": dry_run,
        "slot": slot,
    }

    session = session_scope(settings.db_path)
    run = start_run(session, slot, dry_run)
    try:
        if not dry_run:
            inserted, updated = persist_jobs(session, run, ranked)
            stats["jobs_new"] = inserted
            stats["jobs_updated"] = updated
        else:
            stats["jobs_new"] = len(ranked)
            log.info("dry_run_skip_persist", jobs=len(ranked))

        markdown = render_markdown(ranked, settings, stats, slot)
        stem = report_stem(settings, slot)
        reports_dir: Path = settings.reports_dir
        paths = {
            "markdown": str(write_markdown(reports_dir / f"{stem}.md", markdown)),
            "csv": str(write_csv(reports_dir / f"{stem}.csv", ranked)),
            "json": str(write_json(reports_dir / f"{stem}.json", ranked, stats)),
            "html": str(write_html(reports_dir / f"{stem}.html", ranked[: settings.results.max_report_jobs], markdown.split("## TOP")[0])),
        }
        stats["report_paths"] = paths

        notify_jobs = select_notification_jobs(ranked, settings)
        urgent_jobs = [job for job in ranked if job.is_urgent and (job.is_new or job.is_updated or dry_run)]
        sent = 0
        if notify and not dry_run:
            if notify_jobs:
                sent += dispatch(settings, notify_jobs, markdown, session, run.id, urgent=False)
            if urgent_jobs:
                urgent_body = render_markdown(urgent_jobs, settings, stats, slot)
                sent += dispatch(settings, urgent_jobs, urgent_body, session, run.id, urgent=True)
        stats["notifications_sent"] = sent
        finish_run(
            session,
            run,
            status="ok",
            jobs_fetched=stats["jobs_fetched"],
            jobs_after_remote=after_remote,
            duplicates_removed=duplicates,
            jobs_new=stats["jobs_new"],
            jobs_updated=stats["jobs_updated"],
            notifications_sent=sent,
            provider_stats=provider_stats,
            report_paths=paths,
        )
        log.info("search_complete", **{k: v for k, v in stats.items() if k != "provider_stats"})
        return stats
    except Exception as exc:
        finish_run(session, run, status="failed", error=str(exc), provider_stats=provider_stats)
        raise
    finally:
        session.close()
