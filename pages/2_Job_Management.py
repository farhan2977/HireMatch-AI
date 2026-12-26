"""
pages/2_Job_Management.py
Recruiter page to analyze and save job descriptions to both SQLite and local JSON files.
"""

import json
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from src.database import get_jobs_dir
from src.demo_security import add_job, ensure_storage_ready, is_demo_mode, load_jobs
from src.job_analyzer import analyze_job_description
from src.ui_theme import (
    apply_theme,
    empty_state,
    metric_cards,
    page_header,
    push_toast,
    render_toasts,
    section,
    sidebar_footer,
    skill_chips,
    step_indicator,
    success_banner,
)

st.set_page_config(page_title="HireMatch AI | Job Management", page_icon="▲", layout="wide")
apply_theme()
sidebar_footer()
demo_mode = is_demo_mode()
ensure_storage_ready()

page_header(
    "Job management.",
    (
        "Extract required and preferred skills from raw job descriptions, refine them, "
        "and save roles to your temporary demo session."
        if demo_mode
        else "Extract required and preferred skills from raw job descriptions, refine them, "
        "and save roles to SQLite and local JSON."
    ),
    eyebrow="MODULE 02 · JOB ANALYZER",
)

jobs = load_jobs()
tab_create, tab_saved = st.tabs(["Analyze & save job", f"Saved jobs ({len(jobs)})"])

with tab_create:
    analysis = st.session_state.get("job_analysis")
    saved_flag = st.session_state.get("job_saved_flag", False)
    active_step = 2 if saved_flag else (1 if analysis else 0)
    step_indicator(["Describe role", "Review skills", "Saved"], active_index=active_step)

    section("Describe the role")
    title = st.text_input("Job title", placeholder="e.g. Senior Python Engineer", max_chars=120)
    description = st.text_area(
        "Job description *",
        height=200,
        max_chars=20000,
        placeholder="Paste the full job description with Required Skills / Preferred Skills sections...",
    )
    st.caption("* Required field. Use 'Required Skills:' and 'Preferred Skills:' headings for automatic separation.")

    if st.button("Analyze job description", type="primary"):
        if not description.strip():
            st.error("Enter a job description before analyzing it.")
        else:
            with st.status("Extracting title and canonical skills...", expanded=False) as status:
                st.session_state["job_analysis"] = analyze_job_description(description, title)
                st.session_state["job_saved_flag"] = False
                status.update(label="Analysis ready for review", state="complete")
            push_toast("Job description analyzed. Review skills before saving.", kind="info", title="READY")
            st.rerun()

    analysis = st.session_state.get("job_analysis")
    if analysis:
        section("Review detected skills", "HUMAN-IN-THE-LOOP")
        req_default = analysis["required_skills"]
        pref_default = analysis["preferred_skills"]

        col_req, col_pref = st.columns(2)
        with col_req:
            required = st.multiselect("Required skills", req_default, default=req_default)
            extra_required = st.text_input(
                "Add required skills (comma-separated)",
                placeholder="e.g. Airflow, Terraform",
                max_chars=500,
            )
        with col_pref:
            preferred = st.multiselect("Preferred skills", pref_default, default=pref_default)
            extra_preferred = st.text_input(
                "Add preferred skills (comma-separated)",
                placeholder="e.g. Kubernetes, GraphQL",
                max_chars=500,
            )

        reviewed = {
            **analysis,
            "required_skills": list(
                dict.fromkeys(required + [s.strip() for s in extra_required.split(",") if s.strip()])
            ),
            "preferred_skills": list(
                dict.fromkeys(preferred + [s.strip() for s in extra_preferred.split(",") if s.strip()])
            ),
        }
        reviewed["total_detected_skills"] = len(
            set(reviewed["required_skills"] + reviewed["preferred_skills"])
        )

        metric_cards([
            {"label": "Job title", "value": reviewed["job_title"] or "Untitled Role", "variant": "meta"},
            {"label": "Required skills", "value": len(reviewed["required_skills"])},
            {"label": "Preferred skills", "value": len(reviewed["preferred_skills"])},
            {"label": "Total unique skills", "value": reviewed["total_detected_skills"]},
        ])

        act_left, act_right, _ = st.columns([1.3, 1, 2])
        with act_left:
            save_clicked = st.button("Save reviewed job", type="primary", width="stretch")
        with act_right:
            with st.popover("JSON preview", width="stretch"):
                st.json(reviewed)

        if save_clicked:
            if demo_mode:
                with st.status("Saving role to your session...", expanded=False) as status:
                    job_id = add_job(
                        job_title=reviewed["job_title"] or "Untitled Role",
                        job_description=reviewed["job_description"],
                        required_skills=reviewed["required_skills"],
                        preferred_skills=reviewed["preferred_skills"],
                    )
                    st.session_state["job_saved_flag"] = True
                    status.update(label=f"Saved session job #{job_id}", state="complete")
                success_banner(
                    f"Saved '{reviewed['job_title'] or 'Untitled Role'}' to your temporary session.",
                    f"Session Job ID #{job_id} · not written to shared database or disk",
                )
                push_toast("Job description saved to session only.", kind="success", title="JOB SAVED")
            else:
                with st.status("Saving role locally...", expanded=False) as status:
                    jobs_dir = get_jobs_dir()
                    jobs_dir.mkdir(parents=True, exist_ok=True)
                    record = {**reviewed, "saved_at": datetime.now().astimezone().isoformat()}
                    filename = f"job_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.json"
                    saved_path = jobs_dir / filename
                    saved_path.write_text(json.dumps(record, indent=2), encoding="utf-8")

                    job_id = add_job(
                        job_title=reviewed["job_title"] or "Untitled Role",
                        job_description=reviewed["job_description"],
                        required_skills=reviewed["required_skills"],
                        preferred_skills=reviewed["preferred_skills"],
                    )
                    st.session_state["job_saved_flag"] = True
                    status.update(label=f"Saved job #{job_id}", state="complete")
                success_banner(
                    f"Saved '{reviewed['job_title'] or 'Untitled Role'}' to SQLite and JSON.",
                    f"Job ID #{job_id} · {saved_path}",
                )
                push_toast("Job description saved to SQLite & data/jobs/.", kind="success", title="JOB SAVED")

with tab_saved:
    latest_jobs = load_jobs()
    j_left, j_right = st.columns([4, 1])
    with j_left:
        section("Saved job openings", f"{len(latest_jobs)} total")
    with j_right:
        st.write("")
        with st.popover("Inspect role", width="stretch"):
            if latest_jobs:
                picked = st.selectbox(
                    "Choose role",
                    latest_jobs,
                    format_func=lambda j: j["job_title"],
                    key="inspect_job_select",
                )
                if picked:
                    st.caption("Required skills")
                    skill_chips(picked["required_skills"], "match", "None")
                    st.caption("Preferred skills")
                    skill_chips(picked["preferred_skills"], "preferred", "None")
            else:
                st.caption("No saved jobs yet.")

    if not latest_jobs:
        empty_state(
            "No saved job descriptions found.",
            "Analyze a role in the first tab to save it to SQLite and local JSON.",
        )
    else:
        job_query = st.text_input(
            "Search jobs",
            value="",
            placeholder="Filter by job title or skill...",
            key="job_search",
            max_chars=120,
            label_visibility="collapsed",
        )
        jq = job_query.strip().lower()
        filtered_jobs = (
            [
                j for j in latest_jobs
                if jq in j["job_title"].lower()
                or any(jq in s.lower() for s in j["required_skills"])
                or any(jq in s.lower() for s in j["preferred_skills"])
            ]
            if jq
            else latest_jobs
        )
        if jq:
            st.caption(f"Showing {len(filtered_jobs)} of {len(latest_jobs)} jobs matching '{job_query}'.")

        if not filtered_jobs:
            empty_state(
                "No job openings match your filter.",
                "Try clearing the search query or searching by another title or skill.",
            )
        else:
            jobs_df = pd.DataFrame([
                {
                    "ID": j["id"],
                    "Job Title": j["job_title"],
                    "Required Skills": ", ".join(j["required_skills"]),
                    "Preferred Skills": ", ".join(j["preferred_skills"]),
                    "Total Skills": j["total_detected_skills"],
                    "Created At": j["created_at"],
                }
                for j in filtered_jobs
            ])
            st.dataframe(jobs_df, width="stretch", hide_index=True)

render_toasts()
