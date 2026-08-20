"""JSON export of scored jobs."""

from __future__ import annotations

import json
from pathlib import Path

from app.models import ScoredJob


def write_json(path: Path, jobs: list[ScoredJob], stats: dict | None = None) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "stats": stats or {},
        "jobs": [job.model_dump(mode="json") for job in jobs],
    }
    path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    return path
