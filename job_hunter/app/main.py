"""CLI: search, report, notify, scheduler, dashboard, init, parse-resume."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from app.candidate.profile import load_or_build_profile
from app.candidate.resume_parser import parse_resume
from app.config import Settings, get_settings, reset_settings_cache
from app.logging import configure_logging, get_logger
from app.notifications.dispatcher import dispatch, select_notification_jobs
from app.pipeline import current_slot, report_stem, run_search
from app.reporting.markdown_report import render_markdown
from app.scheduler.scheduler import start_scheduler
from app.storage.database import init_db

log = get_logger("cli")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Faiz Elahi remote U.S. data/AI job hunter")
    parser.add_argument("--config", default=None, help="Path to config.yaml")
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)

    search = sub.add_parser("search", help="Search all (or one) providers and write reports")
    search.add_argument("--source", default=None, help="Limit to one provider, e.g. greenhouse")
    search.add_argument("--dry-run", action="store_true", help="Fetch and score, do not persist or notify")
    search.add_argument("--no-notify", action="store_true")

    sub.add_parser("report", help="Regenerate a report from the latest search without fetching")
    sub.add_parser("notify", help="Send the latest report via configured channels")
    sub.add_parser("scheduler", help="Run twice-daily searches until interrupted")
    sub.add_parser("dashboard", help="Launch the Streamlit dashboard")
    sub.add_parser("init", help="Create the SQLite database")
    sub.add_parser("parse-resume", help="Parse the resume and write candidate_profile.json")
    return parser


def _load_settings(args: argparse.Namespace) -> Settings:
    reset_settings_cache()
    return get_settings(args.config)


def cmd_init(settings: Settings) -> int:
    init_db(settings.db_path)
    print(f"Database ready: {settings.db_path}")
    return 0


def cmd_parse_resume(settings: Settings) -> int:
    text = parse_resume(settings.resume_path)
    profile = load_or_build_profile(settings, text)
    print(f"Wrote profile for {profile.name} with {len(profile.skills)} skills -> {settings.profile_path}")
    return 0


def cmd_search(settings: Settings, args: argparse.Namespace) -> int:
    stats = run_search(
        settings,
        source=args.source,
        dry_run=args.dry_run,
        notify=not args.no_notify,
    )
    paths = stats.get("report_paths") or {}
    print(f"Fetched: {stats['jobs_fetched']}")
    print(f"After remote/score filters: {stats['jobs_after_remote']}")
    print(f"Duplicates removed: {stats['duplicates_removed']}")
    print(f"New: {stats['jobs_new']}  Updated: {stats['jobs_updated']}")
    if paths.get("markdown"):
        print(f"Report: {paths['markdown']}")
    failed = [
        f"{name} ({info.get('error')})"
        for name, info in (stats.get("provider_stats") or {}).items()
        if info.get("status") == "failed"
    ]
    if failed:
        print("Provider failures: " + "; ".join(failed))
    return 0


def cmd_report(settings: Settings) -> int:
    latest = sorted(settings.reports_dir.glob("*.md"), reverse=True)
    if not latest:
        print("No reports yet. Run: python -m app.main search")
        return 1
    print(latest[0].read_text(encoding="utf-8")[:4000])
    print(f"\nFull report: {latest[0]}")
    return 0


def cmd_notify(settings: Settings) -> int:
    json_files = sorted(settings.reports_dir.glob("*.json"), reverse=True)
    if not json_files:
        print("No JSON reports yet. Run search first.")
        return 1
    import json

    from app.models import ScoredJob

    payload = json.loads(json_files[0].read_text(encoding="utf-8"))
    jobs = [ScoredJob.model_validate(item) for item in payload.get("jobs") or []]
    selected = select_notification_jobs(jobs, settings) or jobs[: settings.results.max_notification_jobs]
    markdown = render_markdown(selected, settings, payload.get("stats") or {}, current_slot(settings))
    sent = dispatch(settings, selected, markdown)
    print(f"Notifications attempted across configured channels: {sent}")
    return 0


def cmd_dashboard(settings: Settings) -> int:
    app_path = Path(__file__).resolve().parent / "dashboard" / "streamlit_app.py"
    return subprocess.call(
        [sys.executable, "-m", "streamlit", "run", str(app_path), "--server.headless", "true"],
        cwd=str(settings.root),
    )


def cmd_scheduler(settings: Settings) -> int:
    start_scheduler(settings)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    configure_logging(verbose=args.verbose)
    settings = _load_settings(args)
    commands = {
        "init": lambda: cmd_init(settings),
        "parse-resume": lambda: cmd_parse_resume(settings),
        "search": lambda: cmd_search(settings, args),
        "report": lambda: cmd_report(settings),
        "notify": lambda: cmd_notify(settings),
        "dashboard": lambda: cmd_dashboard(settings),
        "scheduler": lambda: cmd_scheduler(settings),
    }
    return commands[args.command]()


if __name__ == "__main__":
    raise SystemExit(main())
