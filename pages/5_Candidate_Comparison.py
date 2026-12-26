"""
pages/5_Candidate_Comparison.py
Milestones 9-11: Side-by-Side Shortlisted Candidate Comparison View & CSV Export.
Uses unified responsive CSS Grid comparison cards, Avatar Fan-out, and a clean skill matrix.
"""

import streamlit as st

from src.database import convert_results_to_csv
from src.demo_security import ensure_storage_ready, load_candidates, load_jobs
from src.matching_engine import rank_candidates_for_job
from src.ui_theme import (
    apply_theme,
    avatar_fanout,
    comparison_cards,
    empty_state,
    page_header,
    render_toasts,
    section,
    sidebar_footer,
    skeleton_placeholder,
    skill_matrix_table,
)

st.set_page_config(page_title="HireMatch AI | Candidate Comparison", page_icon="▲", layout="wide")
apply_theme()
sidebar_footer()
ensure_storage_ready()

page_header(
    "Side-by-side comparison.",
    "Shortlist multiple candidates for an open role and compare scores, skill alignment, and gaps in one view.",
    eyebrow="MODULE 09-11 · SHORTLIST",
)

candidates = load_candidates()
jobs = load_jobs()

if not jobs or not candidates:
    empty_state(
        "Not enough records to compare.",
        "Ensure at least one job opening and two candidate profiles are saved in SQLite.",
    )
else:
    col_job, col_cands = st.columns([1, 2])

    with col_job:
        selected_job = st.selectbox(
            "Target job opening",
            jobs,
            format_func=lambda j: j["job_title"],
        )

    with col_cands:
        default_shortlist = [c["name"] for c in candidates[:3]]
        candidate_map = {c["name"]: c for c in candidates}
        selected_names = st.multiselect(
            "Shortlisted candidates (2 to 4 recommended)",
            options=list(candidate_map.keys()),
            default=default_shortlist,
        )

    if len(selected_names) < 2:
        empty_state(
            "Select at least two candidates.",
            "Choose 2 or more candidates from the shortlist dropdown above to compare them side by side.",
        )
    else:
        shortlisted_candidates = [candidate_map[name] for name in selected_names]
        avatar_fanout(shortlisted_candidates, label="Shortlisted candidates")

        skel = st.empty()
        skeleton_placeholder(skel, "comparison")
        try:
            with st.spinner("Computing side-by-side comparison..."):
                comparison_results = rank_candidates_for_job(selected_job, shortlisted_candidates)
        finally:
            skel.empty()

        # -------------------------------------------------------------------
        # Responsive Side-by-Side Candidate Comparison Grid (with Odometer)
        # -------------------------------------------------------------------
        section(
            f"Comparison for {selected_job['job_title']}",
            f"{len(comparison_results)} shortlisted",
        )
        comparison_cards(comparison_results)

        # -------------------------------------------------------------------
        # Skill-by-Skill Matrix & Secondary CSV Export
        # -------------------------------------------------------------------
        mat_left, mat_right = st.columns([4, 1])
        with mat_left:
            section("Skill-by-skill coverage matrix")
        with mat_right:
            comp_csv = convert_results_to_csv(
                [{**r, "job_title": selected_job["job_title"]} for r in comparison_results]
            )
            st.write("")
            st.download_button(
                label="Export CSV",
                data=comp_csv,
                file_name="shortlisted_candidate_comparison.csv",
                mime="text/csv",
                width="stretch",
            )

        all_job_skills = [
            (skill, "Required") for skill in selected_job.get("required_skills", [])
        ] + [
            (skill, "Preferred") for skill in selected_job.get("preferred_skills", [])
        ]

        if all_job_skills:
            skill_matrix_table(all_job_skills, comparison_results)
        else:
            empty_state(
                "No structured skills attached to this job.",
                "Add required or preferred skills in Job Management to populate the skill matrix.",
            )

render_toasts()
