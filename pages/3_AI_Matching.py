"""
pages/3_AI_Matching.py
Streamlit page for Milestones 3, 4, and 5 (+ SQLite Persistence & CSV Export):
AI Matching Engine, Multi-Job Matching, and Candidate Ranking.
"""

import streamlit as st

from src.database import convert_results_to_csv
from src.demo_security import (
    add_match_result,
    ensure_storage_ready,
    is_demo_mode,
    load_candidates,
    load_jobs,
)
from src.matching_engine import (
    match_candidate_to_job,
    match_candidate_to_multiple_jobs,
    rank_candidates_for_job,
)
from src.ui_theme import (
    ai_notice,
    apply_theme,
    avatar_fanout,
    empty_state,
    metric_cards,
    page_header,
    panel,
    progress_bar,
    push_toast,
    render_toasts,
    score_badge,
    score_tier,
    section,
    sidebar_footer,
    skeleton_placeholder,
    skill_card,
    success_banner,
)

st.set_page_config(page_title="HireMatch AI | AI Matching & Ranking", page_icon="▲", layout="wide")
apply_theme()
sidebar_footer()
demo_mode = is_demo_mode()
ensure_storage_ready()

h_left, h_right = st.columns([4.2, 1])
with h_left:
    page_header(
        "AI matching and ranking.",
        (
            "Score candidates against roles using local sentence embeddings and explicit skill coverage. "
            "In demo mode, evaluations stay in your session only and export to CSV."
            if demo_mode
            else "Score candidates against roles using local sentence embeddings and explicit skill coverage. "
            "Every evaluation persists to SQLite and exports to CSV."
        ),
        eyebrow="MODULE 03-05 · MATCHING ENGINE",
    )
with h_right:
    st.write("")
    st.write("")
    with st.popover("Scoring formula", width="stretch"):
        st.caption("Default weights (preferred skills present)")
        st.code("Final = 0.60 * Semantic\n      + 0.30 * Required\n      + 0.10 * Preferred", language=None)
        st.caption("No preferred skills listed")
        st.code("Final = 0.65 * Semantic\n      + 0.35 * Required", language=None)
        st.caption("Model: all-MiniLM-L6-v2 (384-d, local CPU, lazy-loaded).")


def render_result_cards(res: dict) -> None:
    """Show polarity-flipped final score card plus three weighted components (odometer)."""
    pref_weight = "10%" if res["has_preferred_skills"] else "n/a"
    sem_weight = "60%" if res["has_preferred_skills"] else "65%"
    req_weight = "30%" if res["has_preferred_skills"] else "35%"
    metric_cards([
        {
            "label": "Final match score",
            "value": f"{res['final_match_score']:.1f}",
            "suffix": "/ 100",
            "caption_html": score_badge(res["final_match_score"]),
            "variant": "featured",
        },
        {
            "label": f"Semantic similarity · {sem_weight}",
            "value": f"{res['semantic_similarity_score']:.1f}",
            "suffix": "%",
        },
        {
            "label": f"Required skills · {req_weight}",
            "value": f"{res['required_skill_coverage']:.1f}",
            "suffix": "%",
        },
        {
            "label": f"Preferred skills · {pref_weight}",
            "value": f"{res['preferred_skill_coverage']:.1f}" if res["has_preferred_skills"] else "—",
            "suffix": "%" if res["has_preferred_skills"] else None,
        },
    ])


def render_skill_breakdown(res: dict) -> None:
    """Matched vs missing skills inside two clean hairline-bordered cards."""
    c1, c2 = st.columns(2)
    with c1:
        skill_card(
            "Required skills",
            res["matched_required_skills"],
            res["missing_required_skills"],
            matched_kind="match",
            empty_matched="No required skills matched.",
            empty_missing="None — all required skills matched.",
        )
    with c2:
        skill_card(
            "Preferred skills",
            res["matched_preferred_skills"],
            res["missing_preferred_skills"],
            matched_kind="preferred",
            empty_matched="No preferred skills matched.",
            empty_missing="None missing.",
        )


tab_single, tab_multijob, tab_candidaterank = st.tabs([
    "Single match",
    "Multi-job match",
    "Candidate ranking",
])

# ==========================================
# TAB 1: Single Match (Milestone 3)
# ==========================================
with tab_single:
    section("Single resume vs. job description", "WEIGHTS · 60% / 30% / 10%")

    col1, col2 = st.columns(2)
    with col1:
        st.caption("CANDIDATE INPUT")
        s_cand_name = st.text_input("Candidate name", value="Jane Doe", key="s_cand_name", max_chars=120)
        s_cand_text = st.text_area(
            "Candidate resume text / summary *",
            value=(
                "Software engineer with 2 years of experience building Python web apps, "
                "REST APIs using FastAPI, and data analysis using Pandas and Scikit-learn. "
                "Familiar with Git and Docker."
            ),
            height=130,
            max_chars=20000,
            key="s_cand_text",
        )
        s_cand_skills = st.text_input(
            "Candidate skills (comma-separated)",
            value="Python, FastAPI, Pandas, Scikit-Learn, Git, Docker",
            max_chars=500,
            key="s_cand_skills",
        )

    with col2:
        st.caption("JOB REQUIREMENTS")
        s_job_title = st.text_input("Job title", value="Junior AI Engineer", key="s_job_title", max_chars=120)
        s_job_desc = st.text_area(
            "Job description *",
            value=(
                "We are seeking a Python developer to assist in building AI-backed applications "
                "and data pipelines. Must have strong Python skills, experience with Pandas, "
                "and familiarity with containerization tools like Docker."
            ),
            height=130,
            max_chars=20000,
            key="s_job_desc",
        )
        s_req_skills = st.text_input(
            "Required skills (comma-separated)",
            value="Python, Pandas, Docker",
            max_chars=500,
            key="s_req_skills",
        )
        s_pref_skills = st.text_input(
            "Preferred skills (comma-separated)",
            value="FastAPI, Scikit-Learn, Kubernetes",
            max_chars=500,
            key="s_pref_skills",
        )

    if st.button("Run single match", type="primary", key="btn_single"):
        if not s_cand_text.strip() and not s_job_desc.strip():
            st.error("Enter a candidate resume summary or job description before running a match.")
        else:
            skel = st.empty()
            skeleton_placeholder(skel, "cards")
            try:
                with st.status("Running local semantic match...", expanded=False) as status:
                    candidate_data = {
                        "name": s_cand_name,
                        "extracted_text": s_cand_text,
                        "skills": [s.strip() for s in s_cand_skills.split(",") if s.strip()],
                    }
                    job_data = {
                        "job_title": s_job_title,
                        "job_description": s_job_desc,
                        "required_skills": [s.strip() for s in s_req_skills.split(",") if s.strip()],
                        "preferred_skills": [s.strip() for s in s_pref_skills.split(",") if s.strip()],
                    }
                    res = match_candidate_to_job(candidate_data, job_data)
                    add_match_result(s_cand_name, s_job_title, res)
                    status.update(label=f"Score computed: {res['final_match_score']:.1f} / 100", state="complete")
            finally:
                skel.empty()
            push_toast(
                f"Matched {s_cand_name} → {s_job_title} ({res['final_match_score']:.1f}/100).",
                kind="success",
                title="MATCH SAVED",
            )

            success_banner(
                (
                    "Evaluation complete and saved to your session only (demo mode)."
                    if demo_mode
                    else "Evaluation complete and saved to SQLite match history."
                ),
                f"{s_cand_name} → {s_job_title} · {res['final_match_score']:.1f} / 100",
            )

            res_left, res_right = st.columns([4, 1])
            with res_left:
                section("Match result", f"{s_cand_name} → {s_job_title}")
            with res_right:
                single_csv = convert_results_to_csv(
                    [{"candidate_name": s_cand_name, "job_title": s_job_title, **res}]
                )
                st.write("")
                st.download_button(
                    label="Export CSV",
                    data=single_csv,
                    file_name="single_match_result.csv",
                    mime="text/csv",
                    key="dl_single_csv",
                    width="stretch",
                )

            render_result_cards(res)
            progress_bar(res["final_match_score"], label="Overall fit")
            panel(res["explanation"])

            section("Skill coverage")
            render_skill_breakdown(res)
            ai_notice(
                "Match scores support recruiter review and do not prove a candidate lacks "
                "unlisted skills or constitute an automated hiring decision."
            )

# ==========================================
# TAB 2: Multi-Job Matching (Milestone 4)
# ==========================================
with tab_multijob:
    section("One candidate across multiple roles", "MILESTONE 04")
    st.caption("Evaluate which open position best aligns with a candidate's experience and skills.")

    mj_cand_name = st.text_input("Candidate name", value="Alex Smith", key="mj_cand_name", max_chars=120)
    mj_cand_text = st.text_area(
        "Candidate resume summary",
        value="Full-stack and Python developer proficient in Python, React, FastAPI, SQL, and Docker.",
        height=100,
        max_chars=20000,
        key="mj_cand_text",
    )
    mj_cand_skills = st.text_input(
        "Candidate skills (comma-separated)",
        value="Python, React, FastAPI, SQL, Docker",
        max_chars=500,
        key="mj_cand_skills",
    )

    section("Open jobs portfolio")
    db_jobs = load_jobs()
    saved_jobs_label = (
        f"Demo Session Jobs ({len(db_jobs)} Jobs)"
        if demo_mode
        else f"Saved SQLite Jobs ({len(db_jobs)} Jobs)"
    )
    mj_jobs_preset = st.radio(
        "Select job pool",
        ["Default Tech Roles (3 Jobs)", saved_jobs_label],
        horizontal=True,
    )

    if st.button("Evaluate candidate across jobs", type="primary", key="btn_mj"):
        candidate_data = {
            "name": mj_cand_name,
            "extracted_text": mj_cand_text,
            "skills": [s.strip() for s in mj_cand_skills.split(",") if s.strip()],
        }

        if mj_jobs_preset == saved_jobs_label and db_jobs:
            jobs_list = db_jobs
        else:
            jobs_list = [
                {
                    "job_title": "Frontend React Developer",
                    "job_description": "Building modern web user interfaces using React, JavaScript, and CSS.",
                    "required_skills": ["React", "JavaScript"],
                    "preferred_skills": ["CSS"],
                },
                {
                    "job_title": "Python Backend Engineer",
                    "job_description": "Developing robust REST APIs and data services with Python and FastAPI.",
                    "required_skills": ["Python", "FastAPI"],
                    "preferred_skills": ["Docker", "SQL"],
                },
                {
                    "job_title": "Senior DevOps Engineer",
                    "job_description": "Managing cloud infrastructure, CI/CD pipelines, Docker, and Kubernetes clusters.",
                    "required_skills": ["Docker", "Kubernetes", "CI/CD"],
                    "preferred_skills": ["Python"],
                },
            ]

        skel = st.empty()
        skeleton_placeholder(skel, "cards")
        try:
            with st.status(f"Ranking {len(jobs_list)} open roles...", expanded=False) as status:
                sorted_jobs = match_candidate_to_multiple_jobs(candidate_data, jobs_list)
                for j_res in sorted_jobs:
                    add_match_result(mj_cand_name, j_res["job_title"], j_res)
                status.update(label=f"Evaluated {len(sorted_jobs)} jobs", state="complete")
        finally:
            skel.empty()
        push_toast(
            f"Ranked {len(sorted_jobs)} roles for {mj_cand_name}.",
            kind="success",
            title="MULTI-JOB COMPLETE",
        )

        success_banner(
            f"Evaluated {mj_cand_name} across {len(sorted_jobs)} open roles.",
            (
                "All evaluations saved to your session only (demo mode)."
                if demo_mode
                else "All evaluations saved to SQLite match history."
            ),
        )

        bar_left, bar_right = st.columns([4, 1])
        with bar_left:
            section("Ranked roles", f"{len(sorted_jobs)} evaluated")
        with bar_right:
            mj_csv = convert_results_to_csv([{"candidate_name": mj_cand_name, **j} for j in sorted_jobs])
            st.write("")
            st.download_button(
                label="Export CSV",
                data=mj_csv,
                file_name="multi_job_matching_results.csv",
                mime="text/csv",
                key="dl_mj_csv",
                width="stretch",
            )

        for idx, j_res in enumerate(sorted_jobs, 1):
            tier_label, _ = score_tier(j_res["final_match_score"])
            with st.expander(
                f"#{idx:02d}  ·  {j_res['job_title']}  —  {j_res['final_match_score']:.1f} / 100  ·  {tier_label}",
                expanded=(idx == 1),
            ):
                render_result_cards(j_res)
                render_skill_breakdown(j_res)
                panel(j_res["explanation"])

# ==========================================
# TAB 3: Candidate Ranking (Milestone 5)
# ==========================================
with tab_candidaterank:
    section("Candidate leaderboard for a role", "MILESTONE 05")
    st.caption("Decision-support leaderboard: sort and compare candidates for a specific opening.")

    cr_job_title = st.text_input("Job opening title", value="AI/Python Engineer", key="cr_job_title", max_chars=120)
    cr_job_desc = st.text_area(
        "Job description & requirements",
        value="Looking for a Python developer with solid experience in Pandas, Scikit-Learn, and Docker.",
        height=100,
        max_chars=20000,
        key="cr_job_desc",
    )
    cr_c1, cr_c2 = st.columns(2)
    with cr_c1:
        cr_req_skills = st.text_input(
            "Required skills (comma-separated)",
            value="Python, Pandas, Docker",
            max_chars=500,
            key="cr_req_skills",
        )
    with cr_c2:
        cr_pref_skills = st.text_input(
            "Preferred skills (comma-separated)",
            value="Scikit-Learn",
            max_chars=500,
            key="cr_pref_skills",
        )

    db_candidates = load_candidates()
    saved_cands_label = (
        f"Demo Session Candidates ({len(db_candidates)} Candidates)"
        if demo_mode
        else f"Saved SQLite Candidates ({len(db_candidates)} Candidates)"
    )
    cand_pool_mode = st.radio(
        "Select candidate pool",
        [saved_cands_label, "Default Sample Candidates (3 Candidates)"],
        horizontal=True,
    )

    if st.button("Rank candidates for this job", type="primary", key="btn_cr"):
        job_data = {
            "job_title": cr_job_title,
            "job_description": cr_job_desc,
            "required_skills": [s.strip() for s in cr_req_skills.split(",") if s.strip()],
            "preferred_skills": [s.strip() for s in cr_pref_skills.split(",") if s.strip()],
        }

        if cand_pool_mode == saved_cands_label and db_candidates:
            candidates_pool = db_candidates
        else:
            candidates_pool = [
                {
                    "name": "Alice Johnson",
                    "extracted_text": "Experienced Java and Spring Boot developer with relational databases.",
                    "skills": ["Java", "Spring Boot", "SQL"],
                },
                {
                    "name": "Bob Williams",
                    "extracted_text": "Python developer skilled in Pandas, NumPy, and Docker containerization.",
                    "skills": ["Python", "Pandas", "NumPy", "Docker"],
                },
                {
                    "name": "Charlie Brown",
                    "extracted_text": (
                        "Junior Python developer with coursework in Machine Learning, Pandas, "
                        "and Scikit-Learn. Uses Docker."
                    ),
                    "skills": ["Python", "Pandas", "Scikit-Learn", "Docker"],
                },
            ]

        skel = st.empty()
        skeleton_placeholder(skel, "cards")
        try:
            with st.status(f"Ranking {len(candidates_pool)} candidates...", expanded=False) as status:
                rankings = rank_candidates_for_job(job_data, candidates_pool)
                for c_res in rankings:
                    add_match_result(c_res["candidate_name"], cr_job_title, c_res)
                status.update(label=f"Ranked {len(rankings)} candidates", state="complete")
        finally:
            skel.empty()

        # Store latest leaderboard so live search filtering does not re-run MiniLM
        st.session_state["last_cr_rankings"] = rankings
        st.session_state["last_cr_job_title"] = cr_job_title
        push_toast(
            f"Ranked {len(rankings)} candidates for {cr_job_title}.",
            kind="success",
            title="LEADERBOARD READY",
        )
        success_banner(
            (
                f"Ranked {len(rankings)} candidates (saved to session only)."
                if demo_mode
                else f"Ranked {len(rankings)} candidates and saved results to SQLite."
            ),
            f"Role: {cr_job_title}",
        )

    saved_rankings = st.session_state.get("last_cr_rankings")
    saved_cr_title = st.session_state.get("last_cr_job_title", cr_job_title)
    if saved_rankings:
        bar_left, bar_right = st.columns([4, 1])
        with bar_left:
            section("Ranked leaderboard", f"{len(saved_rankings)} evaluated · {saved_cr_title}")
        with bar_right:
            cr_csv = convert_results_to_csv([{**c, "job_title": saved_cr_title} for c in saved_rankings])
            st.write("")
            st.download_button(
                label="Export CSV",
                data=cr_csv,
                file_name="candidate_rankings.csv",
                mime="text/csv",
                key="dl_cr_csv",
                width="stretch",
            )

        avatar_fanout(
            [{"name": r["candidate_name"], "skills": r.get("matched_required_skills", [])} for r in saved_rankings],
            label="Ranked shortlist",
        )
        cr_query = st.text_input(
            "Filter ranked candidates",
            value="",
            placeholder="Filter leaderboard by candidate name or matched skill...",
            key="cr_filter",
            max_chars=120,
            label_visibility="collapsed",
        )
        crq = cr_query.strip().lower()
        shown_rankings = (
            [
                r for r in saved_rankings
                if crq in r["candidate_name"].lower()
                or any(crq in s.lower() for s in r.get("matched_required_skills", []) + r.get("matched_preferred_skills", []))
            ]
            if crq
            else saved_rankings
        )
        if not shown_rankings:
            empty_state(
                "No ranked candidates match your filter.",
                "Clear the search filter to view the full leaderboard.",
            )
        else:
            for rank, c_res in enumerate(shown_rankings, 1):
                tier_label, _ = score_tier(c_res["final_match_score"])
                with st.expander(
                    f"#{rank:02d}  ·  {c_res['candidate_name']}  —  {c_res['final_match_score']:.1f} / 100  ·  {tier_label}",
                    expanded=(rank == 1),
                ):
                    render_result_cards(c_res)
                    render_skill_breakdown(c_res)
                    panel(c_res["explanation"])

        ai_notice(
            "Rankings are decision-support aids based on textual relevance and explicit skill overlap. "
            "They do not constitute automated rejection or hiring decisions."
        )

render_toasts()
