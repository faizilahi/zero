"""Compatibility wrapper — schema is created via SQLAlchemy metadata."""

from pathlib import Path

from app.storage.database import init_db


def migrate(db_path: Path) -> None:
    init_db(db_path)
