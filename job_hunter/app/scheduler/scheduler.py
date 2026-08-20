"""APScheduler twice-daily runner. Times come from config.yaml."""

from __future__ import annotations

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import Settings
from app.logging import get_logger
from app.pipeline import run_search

log = get_logger("scheduler")


def _cron(hhmm: str, timezone: str) -> CronTrigger:
    hour, minute = hhmm.split(":")
    return CronTrigger(hour=int(hour), minute=int(minute), timezone=timezone)


def start_scheduler(settings: Settings) -> None:
    scheduler = BlockingScheduler(timezone=settings.schedule.timezone)
    scheduler.add_job(
        lambda: run_search(settings, slot="morning"),
        trigger=_cron(settings.schedule.morning, settings.schedule.timezone),
        id="morning_search",
        replace_existing=True,
        max_instances=1,
    )
    scheduler.add_job(
        lambda: run_search(settings, slot="evening"),
        trigger=_cron(settings.schedule.evening, settings.schedule.timezone),
        id="evening_search",
        replace_existing=True,
        max_instances=1,
    )
    log.info(
        "scheduler_started",
        morning=settings.schedule.morning,
        evening=settings.schedule.evening,
        timezone=settings.schedule.timezone,
    )
    scheduler.start()
