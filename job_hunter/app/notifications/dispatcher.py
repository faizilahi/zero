"""Dispatch notifications across configured channels."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from app.config import Settings
from app.logging import get_logger
from app.models import ScoredJob
from app.notifications.desktop import DesktopNotifier
from app.notifications.discord import DiscordNotifier
from app.notifications.email import EmailNotifier
from app.notifications.slack import SlackNotifier
from app.notifications.telegram import TelegramNotifier
from app.storage.database import record_notification
from sqlalchemy.orm import Session

log = get_logger("notify")


def email_subject(settings: Settings, jobs: list[ScoredJob], when: datetime | None = None) -> str:
    tz = ZoneInfo(settings.schedule.timezone)
    date = (when or datetime.now(tz)).strftime("%Y-%m-%d")
    return f"REMOTE DATA/AI JOB ALERT — {date} — {len(jobs)} New Matches"


def select_notification_jobs(jobs: list[ScoredJob], settings: Settings) -> list[ScoredJob]:
    strong = [
        job
        for job in jobs
        if job.fit_score >= settings.thresholds.notification_score and (job.is_new or job.is_updated)
    ]
    return strong[: settings.results.max_notification_jobs]


def dispatch(
    settings: Settings,
    jobs: list[ScoredJob],
    body: str,
    session: Session | None = None,
    run_id: int | None = None,
    urgent: bool = False,
) -> int:
    notifiers = [
        EmailNotifier(settings),
        TelegramNotifier(settings),
        SlackNotifier(settings),
        DiscordNotifier(settings),
        DesktopNotifier(settings),
    ]
    subject = email_subject(settings, jobs)
    if urgent:
        subject = "URGENT: " + subject
    sent = 0
    for notifier in notifiers:
        if not notifier.configured():
            continue
        try:
            notifier.send(subject, body, jobs, urgent=urgent)
            sent += 1
            if session is not None:
                record_notification(session, run_id, notifier.name, subject, body[:4000], None, urgent, "sent")
            log.info("notification_sent", channel=notifier.name, jobs=len(jobs))
        except Exception as exc:  # noqa: BLE001
            log.warning("notification_failed", channel=notifier.name, error=str(exc))
            if session is not None:
                record_notification(session, run_id, notifier.name, subject, body[:4000], None, urgent, "failed", str(exc))
    return sent
