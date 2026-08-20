"""Lightweight Streamlit dashboard for discovered jobs."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import streamlit as st
from sqlalchemy import select

from app.config import get_settings
from app.storage.database import init_db, session_scope, set_job_status
from app.storage.models import Job


def _load_frame() -> pd.DataFrame:
    settings = get_settings()
    init_db(settings.db_path)
    session = session_scope(settings.db_path)
    try:
        rows = session.scalars(select(Job).where(Job.is_test_data.is_(False))).all()
        records = []
        for job in rows:
            records.append(
                {
                    "id": job.id,
                    "title": job.title,
                    "company": job.company,
                    "fit_score": job.fit_score,
                    "salary_min": job.salary_min,
                    "salary_max": job.salary_max,
                    "salary_status": job.salary_status,
                    "employment_type": job.employment_type,
                    "remote_confidence": job.remote_confidence,
                    "status": job.status,
                    "posted_at": job.posted_at,
                    "discovered_at": job.discovered_at,
                    "source": job.source,
                    "apply_url": job.preferred_apply_url or job.apply_url or job.source_url,
                    "matching_skills": ", ".join(job.matching_skills or []),
                }
            )
        return pd.DataFrame.from_records(records)
    finally:
        session.close()


st.set_page_config(page_title="Faiz Elahi Job Hunter", layout="wide")
st.title("Remote U.S. Data/AI Job Hunter")
settings = get_settings()
df = _load_frame()

if df.empty:
    st.info("No jobs stored yet. Run `python -m app.main search` from the job_hunter directory.")
    st.stop()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total discovered", len(df))
col2.metric("Strong matches", int((df["fit_score"] >= settings.thresholds.notification_score).sum()))
col3.metric("Applied", int((df["status"] == "APPLIED").sum()))
col4.metric("Interviewing", int((df["status"] == "INTERVIEW").sum()))

st.sidebar.header("Filters")
min_fit = st.sidebar.slider("Minimum fit score", 0, 100, settings.thresholds.minimum_fit_score)
title_q = st.sidebar.text_input("Title contains")
company_q = st.sidebar.text_input("Company contains")
skill_q = st.sidebar.text_input("Skill contains")
status_q = st.sidebar.multiselect("Status", sorted(df["status"].dropna().unique().tolist()))
type_q = st.sidebar.multiselect("Employment type", sorted(df["employment_type"].dropna().unique().tolist()))

view = df[df["fit_score"] >= min_fit]
if title_q:
    view = view[view["title"].str.contains(title_q, case=False, na=False)]
if company_q:
    view = view[view["company"].str.contains(company_q, case=False, na=False)]
if skill_q:
    view = view[view["matching_skills"].str.contains(skill_q, case=False, na=False)]
if status_q:
    view = view[view["status"].isin(status_q)]
if type_q:
    view = view[view["employment_type"].isin(type_q)]
view = view.sort_values("fit_score", ascending=False)

left, right = st.columns(2)
with left:
    st.bar_chart(df.groupby("company")["id"].count().sort_values(ascending=False).head(15))
    st.caption("Top companies")
with right:
    st.bar_chart(df["fit_score"])
    st.caption("Fit score distribution")

st.dataframe(view.drop(columns=["matching_skills"]), use_container_width=True, hide_index=True)

st.subheader("Update a job")
job_id = st.number_input("Job id", min_value=1, step=1)
c1, c2, c3, c4 = st.columns(4)
session = session_scope(settings.db_path)
try:
    if c1.button("Mark Interested"):
        set_job_status(session, int(job_id), "INTERESTED")
        st.success("Marked INTERESTED")
    if c2.button("Mark Applied"):
        set_job_status(session, int(job_id), "APPLIED")
        st.success("Marked APPLIED")
    if c3.button("Skip"):
        set_job_status(session, int(job_id), "SKIPPED")
        st.success("Marked SKIPPED")
    selected = view[view["id"] == int(job_id)]
    if c4.button("Open Job") and not selected.empty:
        st.markdown(f"[Open application link]({selected.iloc[0]['apply_url']})")
finally:
    session.close()

st.download_button("Export CSV", view.to_csv(index=False).encode("utf-8-sig"), "jobs.csv", "text/csv")
