"""Structured logging with secret redaction."""

from __future__ import annotations

import logging
import re
import sys
from typing import Any

import structlog

from app.config import get_settings

_SECRET_PATTERN = re.compile(
    r"(api[_-]?key|token|password|secret|webhook|authorization|bearer)\s*[:=]\s*\S+",
    re.IGNORECASE,
)


def _redact(value: str) -> str:
    settings = get_settings()
    secrets = [
        settings.env.smtp_password,
        settings.env.smtp_user,
        settings.env.telegram_bot_token,
        settings.env.slack_webhook_url,
        settings.env.discord_webhook_url,
        settings.env.openai_api_key,
        settings.env.anthropic_api_key,
        settings.env.gemini_api_key,
    ]
    redacted = value
    for secret in secrets:
        if secret:
            redacted = redacted.replace(secret, "***REDACTED***")
    return _SECRET_PATTERN.sub(lambda m: m.group(1) + "=***REDACTED***", redacted)


def _redact_event(_: Any, __: str, event_dict: dict[str, Any]) -> dict[str, Any]:
    for key, value in list(event_dict.items()):
        if isinstance(value, str):
            event_dict[key] = _redact(value)
        elif isinstance(value, dict):
            event_dict[key] = {
                inner_key: _redact(inner_val) if isinstance(inner_val, str) else inner_val
                for inner_key, inner_val in value.items()
            }
    return event_dict


def configure_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(format="%(message)s", stream=sys.stdout, level=level)
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            _redact_event,
            structlog.dev.ConsoleRenderer() if sys.stderr.isatty() else structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name or "job_hunter")
