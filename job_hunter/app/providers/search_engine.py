"""Query generation helper used by remote-board providers."""

from __future__ import annotations

from app.config import load_named_yaml


def generated_queries() -> list[str]:
    configured = load_named_yaml("queries.yaml").get("queries") or []
    return [str(item) for item in configured]
