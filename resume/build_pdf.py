#!/usr/bin/env python3
"""Build a plain ATS PDF resume from faiz_elahi_epic_developer.md."""

from pathlib import Path

from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate

SRC = Path(__file__).with_name("faiz_elahi_epic_developer.md")
OUT = Path(__file__).with_name("faiz_elahi_epic_developer.pdf")

SECTION_HEADERS = {
    "SUMMARY",
    "CORE SKILLS",
    "EXPERIENCE",
    "SELECTED OUTCOMES",
    "RELIABILITY, MODELING, AND DELIVERY",
    "SNOWFLAKE PLATFORM DETAIL",
    "LEGACY AND ENTERPRISE DATABASES",
    "INFRASTRUCTURE AS CODE",
    "EDUCATION",
    "CERTIFICATIONS",
    "WORK AUTHORIZATION",
}

JOB_TITLE_PREFIXES = (
    "Sr. Epic Analytics",
    "Sr. Analytics",
    "Analytics & Data Engineer",
    "Data Engineer",
)


def esc(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def looks_like_job_header(line: str) -> bool:
    return any(line.startswith(prefix) for prefix in JOB_TITLE_PREFIXES) and " - " in line


def looks_like_dates(line: str) -> bool:
    months = (
        "Jan ",
        "Feb ",
        "Mar ",
        "Apr ",
        "May ",
        "Jun ",
        "Jul ",
        "Aug ",
        "Sep ",
        "Oct ",
        "Nov ",
        "Dec ",
    )
    return line[:4] in months and " - " in line and line[4:8].isdigit()


def build():
    lines = SRC.read_text(encoding="ascii").splitlines()
    styles = getSampleStyleSheet()
    name = ParagraphStyle(
        "Name",
        parent=styles["Normal"],
        fontName="Times-Bold",
        fontSize=16,
        leading=19,
        spaceAfter=3,
        alignment=TA_LEFT,
    )
    subtitle = ParagraphStyle(
        "Subtitle",
        parent=styles["Normal"],
        fontName="Times-Roman",
        fontSize=11,
        leading=14,
        spaceAfter=2,
    )
    header_meta = ParagraphStyle(
        "HeaderMeta",
        parent=styles["Normal"],
        fontName="Times-Roman",
        fontSize=10,
        leading=13,
        spaceAfter=1,
    )
    section = ParagraphStyle(
        "SectionHead",
        parent=styles["Normal"],
        fontName="Times-Bold",
        fontSize=12,
        leading=14,
        spaceBefore=10,
        spaceAfter=3,
    )
    job = ParagraphStyle(
        "JobHead",
        parent=styles["Normal"],
        fontName="Times-Bold",
        fontSize=11,
        leading=13,
        spaceBefore=8,
        spaceAfter=0,
    )
    dates = ParagraphStyle(
        "Dates",
        parent=styles["Normal"],
        fontName="Times-Italic",
        fontSize=10.5,
        leading=13,
        spaceAfter=2,
    )
    body = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontName="Times-Roman",
        fontSize=10.5,
        leading=13,
        spaceAfter=3,
    )
    bullet = ParagraphStyle(
        "BulletBody",
        parent=styles["Normal"],
        fontName="Times-Roman",
        fontSize=10.5,
        leading=13,
        leftIndent=14,
        firstLineIndent=-10,
        spaceAfter=2,
    )

    story = []
    i = 0
    story.append(Paragraph(esc(lines[i]), name))
    i += 1
    story.append(Paragraph(esc(lines[i]), subtitle))
    i += 1
    while i < len(lines) and lines[i].strip() and lines[i].strip() not in SECTION_HEADERS:
        story.append(Paragraph(esc(lines[i]), header_meta))
        i += 1

    while i < len(lines):
        line = lines[i].rstrip()
        if not line:
            i += 1
            continue
        if line in SECTION_HEADERS:
            story.append(Paragraph(esc(line), section))
            story.append(HRFlowable(width="100%", thickness=0.8, color="black", spaceAfter=4))
            i += 1
            continue
        if line.startswith("- "):
            story.append(Paragraph(esc("- " + line[2:]), bullet))
            i += 1
            continue
        if looks_like_job_header(line):
            story.append(Paragraph(esc(line), job))
            i += 1
            continue
        if looks_like_dates(line):
            story.append(Paragraph(esc(line), dates))
            i += 1
            continue
        story.append(Paragraph(esc(line), body))
        i += 1

    doc = SimpleDocTemplate(
        str(OUT),
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.5 * inch,
        bottomMargin=0.5 * inch,
        title="Faiz Elahi - Epic Developer Resume",
        author="Faiz Elahi",
    )
    doc.build(story)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    build()
