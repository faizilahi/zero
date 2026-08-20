"""Resume parser PII stripping and profile build."""

from pathlib import Path

from app.candidate.profile import build_profile
from app.candidate.resume_parser import parse_resume
from app.config import get_settings


def test_parse_resume_strips_email_and_phone(tmp_path: Path):
    resume = tmp_path / "resume.txt"
    resume.write_text(
        "Faiz Elahi\nemail: faiz@example.com\nphone: 555-123-4567\nSnowflake dbt Python SQL\n",
        encoding="utf-8",
    )
    text = parse_resume(resume)
    assert "faiz@example.com" not in text
    assert "555-123-4567" not in text
    assert "Snowflake" in text


def test_profile_from_bundled_resume():
    settings = get_settings()
    text = parse_resume(settings.resume_path)
    profile = build_profile(text, settings)
    assert profile.name == "Faiz Elahi"
    assert profile.years_experience == 11
    assert any("snowflake" in s.lower() for s in profile.skills)
    assert "faiz@" not in profile.experience_text.lower()
