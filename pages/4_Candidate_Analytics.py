"""
pages/4_Candidate_Analytics.py
Milestones 8-10: Candidate Pool Analytics Dashboard.
Theme-aware Altair charts styled with DESIGN.md light and dark tokens.
"""

from collections import Counter
from html import escape

import altair as alt
import pandas as pd
import streamlit as st

from src.database import convert_results_to_csv
from src.demo_security import (
    add_match_result,
    ensure_storage_ready,
    is_demo_mode,
    load_candidates,
    load_jobs,
)
from src.matching_engine import rank_candidates_for_job
from src.ui_theme import (
    apply_theme,
    empty_state,
    get_theme_tokens,
    metric_cards,
    page_header,
    push_toast,
    render_toasts,
    score_badge,
    section,
    sidebar_footer,
    skeleton_placeholder,
    skill_chips,
    success_banner,
)

st.set_page_config(page_title="HireMatch AI | Candidate Analytics", page_icon="▲", layout="wide")
apply_theme()
sidebar_footer()
demo_mode = is_demo_mode()
ensure_storage_ready()

tokens = get_theme_tokens()

page_header(
    "Candidate pool analytics.",
    "Inspect score distributions, component breakdowns, and required skill gaps across your saved candidate pool.",
    eyebrow="MODULE 08-10 · ANALYTICS",
)


def _style_chart(chart: alt.Chart, t: dict[str, str]) -> alt.Chart:
    """Apply active light/dark DESIGN.md styling to every Altair chart."""
    return (
        chart.properties(background="transparent")
        .configure_view(stroke=None)
        .configure_axis(
            labelColor=t["caption"],
            titleColor=t["caption"],
            gridColor=t["hairline"],
            domainColor=t["hairline"],
            tickColor=t["hairline"],
            labelFont="Geist Mono, ui-monospace, Consolas, monospace",
            titleFont="Geist, Inter, system-ui, sans-serif",
            labelFontSize=11,
            titleFontSize=12,
            titleFontWeight=500,
        )
        .configure_legend(
            labelColor=t["body"],
            titleColor=t["caption"],
            labelFont="Geist, Inter, system-ui, sans-serif",
            titleFont="Geist Mono, ui-monospace, Consolas, monospace",
            labelFontSize=12,
            titleFontSize=11,
            orient="top",
            symbolType="square",
        )
    )


candidates = load_candidates()
jobs = load_jobs()

if not jobs or not candidates:
    empty_state(
        "No analytics data available yet.",
        "Save at least one job description and one candidate profile to compute pool analytics.",
    )
else:
    j_sel, j_info = st.columns([4, 1])
    with j_sel:
        selected_job = st.selectbox(
            "Target job opening",
            jobs,
            format_func=lambda j: f"{j['job_title']}  ·  Required: {', '.join(j['required_skills']) or 'None'}",
        )
    with j_info:
        st.write("")
        with st.popover("Role skills", width="stretch"):
            if selected_job:
                st.caption("Required skills")
                skill_chips(selected_job.get("required_skills", []), "match", "None")
                st.caption("Preferred skills")
                skill_chips(selected_job.get("preferred_skills", []), "preferred", "None")

    if selected_job:
        skel = st.empty()
        skeleton_placeholder(skel, "charts")
        try:
            with st.spinner("Computing analytics across candidate pool..."):
                rankings = rank_candidates_for_job(selected_job, candidates)
        finally:
            skel.empty()

        scores = [r["final_match_score"] for r in rankings]
        req_covs = [r["required_skill_coverage"] for r in rankings]
        top_score = max(scores)
        avg_score = sum(scores) / len(scores)

        metric_cards([
            {"label": "Candidates evaluated", "value": len(rankings)},
            {
                "label": "Top match",
                "value": f"{top_score:.1f}",
                "suffix": "/ 100",
                "caption_html": f"{escape(rankings[0]['candidate_name'])} &nbsp; {score_badge(top_score)}",
                "variant": "featured",
            },
            {
                "label": "Pool average",
                "value": f"{avg_score:.1f}",
                "suffix": "/ 100",
                "caption_html": score_badge(avg_score),
            },
            {
                "label": "Avg required coverage",
                "value": f"{sum(req_covs) / len(req_covs):.1f}",
                "suffix": "%",
            },
        ])

        # -------------------------------------------------------------------
        # Chart 1 & Chart 2: Final Match Scores & Score Tier Distribution
        # -------------------------------------------------------------------
        c_left, c_right = st.columns(2)

        with c_left:
            section("Final match score by candidate")
            score_df = pd.DataFrame([
                {
                    "Candidate": r["candidate_name"],
                    "Score": r["final_match_score"],
                    "Tier": "Top match" if idx == 0 else "Other",
                }
                for idx, r in enumerate(rankings)
            ])
            score_chart = (
                alt.Chart(score_df)
                .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
                .encode(
                    x=alt.X("Candidate:N", sort="-y", axis=alt.Axis(labelAngle=0, title=None)),
                    y=alt.Y("Score:Q", scale=alt.Scale(domain=[0, 100]), title="Score (0-100)"),
                    color=alt.Color(
                        "Tier:N",
                        scale=alt.Scale(
                            domain=["Top match", "Other"],
                            range=[tokens["chart_top"], tokens["chart_ink"]],
                        ),
                        legend=None,
                    ),
                    tooltip=[
                        alt.Tooltip("Candidate:N"),
                        alt.Tooltip("Score:Q", format=".1f", title="Final score"),
                    ],
                )
                .properties(height=280)
            )
            st.altair_chart(_style_chart(score_chart, tokens), width="stretch", theme=None)

        with c_right:
            section("Score tier distribution")
            tier_order = ["High (70-100)", "Moderate (40-69)", "Low (<40)"]
            bucket_df = pd.DataFrame([
                {"Score tier": "High (70-100)", "Candidates": sum(1 for s in scores if s >= 70)},
                {"Score tier": "Moderate (40-69)", "Candidates": sum(1 for s in scores if 40 <= s < 70)},
                {"Score tier": "Low (<40)", "Candidates": sum(1 for s in scores if s < 40)},
            ])
            tier_chart = (
                alt.Chart(bucket_df)
                .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
                .encode(
                    x=alt.X("Score tier:N", sort=tier_order, axis=alt.Axis(labelAngle=0, title=None)),
                    y=alt.Y("Candidates:Q", axis=alt.Axis(tickMinStep=1, title="Count")),
                    color=alt.Color(
                        "Score tier:N",
                        scale=alt.Scale(
                            domain=tier_order,
                            range=[tokens["chart_top"], tokens["chart_warn"], tokens["chart_err"]],
                        ),
                        legend=None,
                    ),
                    tooltip=[
                        alt.Tooltip("Score tier:N"),
                        alt.Tooltip("Candidates:Q", title="Candidate count"),
                    ],
                )
                .properties(height=280)
            )
            st.altair_chart(_style_chart(tier_chart, tokens), width="stretch", theme=None)

        # -------------------------------------------------------------------
        # Chart 3: Component Breakdown (Grouped Bars)
        # -------------------------------------------------------------------
        section("Component breakdown across candidates", "PERCENTAGE SCALE")
        comp_rows = []
        for r in rankings:
            comp_rows.extend([
                {"Candidate": r["candidate_name"], "Component": "Semantic similarity", "Value": r["semantic_similarity_score"]},
                {"Candidate": r["candidate_name"], "Component": "Required skills", "Value": r["required_skill_coverage"]},
                {"Candidate": r["candidate_name"], "Component": "Preferred skills", "Value": r["preferred_skill_coverage"]},
            ])
        comp_df = pd.DataFrame(comp_rows)
        comp_order = ["Semantic similarity", "Required skills", "Preferred skills"]
        comp_chart = (
            alt.Chart(comp_df)
            .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
            .encode(
                x=alt.X("Candidate:N", axis=alt.Axis(labelAngle=0, title=None)),
                xOffset=alt.XOffset("Component:N", sort=comp_order),
                y=alt.Y("Value:Q", scale=alt.Scale(domain=[0, 100]), title="Percentage (%)"),
                color=alt.Color(
                    "Component:N",
                    sort=comp_order,
                    scale=alt.Scale(
                        domain=comp_order,
                        range=[tokens["chart_ink"], tokens["chart_top"], tokens["chart_violet"]],
                    ),
                    title=None,
                ),
                tooltip=[
                    alt.Tooltip("Candidate:N"),
                    alt.Tooltip("Component:N"),
                    alt.Tooltip("Value:Q", format=".1f", title="Score (%)"),
                ],
            )
            .properties(height=300)
        )
        st.altair_chart(_style_chart(comp_chart, tokens), width="stretch", theme=None)

        # -------------------------------------------------------------------
        # Chart 4: Required Skill Supply & Gap (Horizontal Bars)
        # -------------------------------------------------------------------
        section("Required skill supply and gap")
        req_skills_list = selected_job.get("required_skills", [])
        if req_skills_list:
            matched_counter = Counter(skill for r in rankings for skill in r["matched_required_skills"])
            missing_counter = Counter(skill for r in rankings for skill in r["missing_required_skills"])
            gap_rows = []
            for skill in req_skills_list:
                gap_rows.append({"Required skill": skill, "Status": "Matched", "Candidates": matched_counter.get(skill, 0)})
                gap_rows.append({"Required skill": skill, "Status": "Missing", "Candidates": missing_counter.get(skill, 0)})
            gap_df = pd.DataFrame(gap_rows)
            gap_chart = (
                alt.Chart(gap_df)
                .mark_bar(cornerRadiusTopRight=3, cornerRadiusBottomRight=3)
                .encode(
                    y=alt.Y("Required skill:N", sort=req_skills_list, axis=alt.Axis(title=None)),
                    yOffset=alt.YOffset("Status:N", sort=["Matched", "Missing"]),
                    x=alt.X("Candidates:Q", axis=alt.Axis(tickMinStep=1, title="Candidates")),
                    color=alt.Color(
                        "Status:N",
                        sort=["Matched", "Missing"],
                        scale=alt.Scale(
                            domain=["Matched", "Missing"],
                            range=[tokens["chart_match"], tokens["chart_err"]],
                        ),
                        title=None,
                    ),
                    tooltip=[
                        alt.Tooltip("Required skill:N"),
                        alt.Tooltip("Status:N"),
                        alt.Tooltip("Candidates:Q", title="Candidates"),
                    ],
                )
                .properties(height=max(200, len(req_skills_list) * 44))
            )
            st.altair_chart(_style_chart(gap_chart, tokens), width="stretch", theme=None)
        else:
            empty_state(
                "No required skills listed for this role.",
                "Add required skills in Job Management to inspect pool supply and skill gaps.",
            )

        # -------------------------------------------------------------------
        # Export & Save Table
        # -------------------------------------------------------------------
        section("Analytics table and export", f"{len(rankings)} candidates")
        col_btn1, col_btn2, _ = st.columns([1.4, 1, 2])
        with col_btn1:
            if st.button("Save pool evaluations to history", type="primary", width="stretch"):
                for r in rankings:
                    add_match_result(r["candidate_name"], selected_job["job_title"], r)
                success_banner(
                    (
                        f"Saved {len(rankings)} pool evaluations to your session only (demo mode)."
                        if demo_mode
                        else f"Saved {len(rankings)} pool evaluations to SQLite match history."
                    ),
                    f"Role: {selected_job['job_title']}",
                )
                push_toast("Analytics evaluations saved to match history.", kind="success", title="SAVED")
        with col_btn2:
            csv_str = convert_results_to_csv(
                [{**r, "job_title": selected_job["job_title"]} for r in rankings]
            )
            st.download_button(
                label="Download analytics CSV",
                data=csv_str,
                file_name="candidate_pool_analytics.csv",
                mime="text/csv",
                width="stretch",
            )

        table_df = pd.DataFrame([
            {
                "Rank": idx,
                "Candidate Name": r["candidate_name"],
                "Final Score": r["final_match_score"],
                "Semantic (%)": r["semantic_similarity_score"],
                "Required Coverage (%)": r["required_skill_coverage"],
                "Preferred Coverage (%)": r["preferred_skill_coverage"],
                "Matched Required": ", ".join(r["matched_required_skills"]),
                "Missing Required": ", ".join(r["missing_required_skills"]),
            }
            for idx, r in enumerate(rankings, 1)
        ])
        st.dataframe(
            table_df,
            width="stretch",
            hide_index=True,
            column_config={
                "Final Score": st.column_config.ProgressColumn(
                    "Final Score", min_value=0, max_value=100, format="%.1f"
                ),
            },
        )

render_toasts()
