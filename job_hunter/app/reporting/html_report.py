"""Standalone HTML report."""

from __future__ import annotations

from pathlib import Path

from jinja2 import Template

from app.models import ScoredJob

TEMPLATE = Template(
    """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <title>Remote Job Report</title>
  <style>
    body { font-family: Georgia, serif; max-width: 960px; margin: 2rem auto; color: #222; }
    .job { border: 1px solid #ddd; padding: 1rem 1.2rem; margin-bottom: 1rem; }
    .score { font-weight: bold; }
    a { color: #0b57d0; }
  </style>
</head>
<body>
  <h1>Remote Job Report</h1>
  <p>{{ summary }}</p>
  {% for job in jobs %}
  <article class="job">
    <h2>{{ loop.index }}. {{ job.title }} — {{ job.company }}</h2>
    <p class="score">Fit {{ job.fit_score }}/100 | Remote {{ job.remote_type }} ({{ job.remote_confidence }}) | {{ job.salary_status }}</p>
    <p>{{ job.why_good_fit }}</p>
    <p><a href="{{ job.preferred_apply_url or job.apply_url or job.source_url }}">Application link</a></p>
  </article>
  {% endfor %}
</body>
</html>
"""
)


def write_html(path: Path, jobs: list[ScoredJob], summary: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(TEMPLATE.render(jobs=jobs, summary=summary), encoding="utf-8")
    return path
