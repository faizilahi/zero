#!/usr/bin/env python3
"""Build a plain ATS Word resume from faiz_elahi_epic_developer.md."""

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Inches, Pt, RGBColor

SRC = Path(__file__).with_name("faiz_elahi_epic_developer.md")
OUT = Path(__file__).with_name("faiz_elahi_epic_developer.docx")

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


def set_run_font(run, name="Times New Roman", size=10.5, bold=False):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.bold = bold
    run.font.color.rgb = RGBColor(0, 0, 0)


def add_bottom_border(paragraph):
    p = paragraph._p
    pPr = p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "8")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "000000")
    pBdr.append(bottom)
    pPr.append(pBdr)


def tight_paragraph(doc, text, size=10.5, bold=False, space_after=2, space_before=0, align=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.08
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    if align:
        p.alignment = align
    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold)
    return p


def add_bullet(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.08
    p.paragraph_format.left_indent = Inches(0.25)
    p.paragraph_format.first_line_indent = Inches(-0.15)
    run = p.add_run("- " + text)
    set_run_font(run, size=10.5)
    return p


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
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(0.55)
    section.bottom_margin = Inches(0.5)
    section.left_margin = Inches(0.65)
    section.right_margin = Inches(0.65)

    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(10.5)
    style.font.color.rgb = RGBColor(0, 0, 0)

    i = 0
    # Header block
    tight_paragraph(doc, lines[i], size=16, bold=True, space_after=2)
    i += 1
    tight_paragraph(doc, lines[i], size=11, bold=False, space_after=2)
    i += 1
    while i < len(lines) and lines[i].strip() and lines[i].strip() not in SECTION_HEADERS:
        tight_paragraph(doc, lines[i], size=10.5, space_after=1)
        i += 1

    while i < len(lines):
        line = lines[i].rstrip()
        if not line:
            i += 1
            continue
        if line in SECTION_HEADERS:
            p = tight_paragraph(doc, line, size=12, bold=True, space_before=10, space_after=4)
            add_bottom_border(p)
            i += 1
            continue
        if line.startswith("- "):
            add_bullet(doc, line[2:])
            i += 1
            continue
        if looks_like_job_header(line):
            tight_paragraph(doc, line, size=11, bold=True, space_before=8, space_after=0)
            i += 1
            continue
        if looks_like_dates(line):
            tight_paragraph(doc, line, size=10.5, bold=False, space_after=2)
            i += 1
            continue
        tight_paragraph(doc, line, size=10.5, space_after=3)
        i += 1

    doc.save(OUT)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    build()
