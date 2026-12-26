"""
app.py
HireMatch AI — Recruiter Dashboard Hub, Resume Parser (Milestone 1),
Candidate Profile Storage, and Match History Lookup (Milestones 6-11).
"""

import pandas as pd
import streamlit as st

from src.database import convert_results_to_csv
from src.demo_security import (
    add_candidate,
    ensure_storage_ready,
    is_demo_mode,
    load_candidates,
    load_jobs,
    load_match_history,
    mask_email,
    mask_phone,
    sanitize_dataframe_for_csv,
)
from src.job_analyzer import _find_skills
from src.resume_parser import parse_resume
from src.ui_theme import (
    apply_theme,
    avatar_fanout,
    empty_state,
    hero,
    metric_cards,
    push_toast,
    render_toasts,
    score_badge,
    section,
    sidebar_footer,
    skill_chips,
    step_indicator,
    success_banner,
)

st.set_page_config(page_title="HireMatch AI | Recruiter Dashboard", page_icon="▲", layout="wide")
apply_theme()
sidebar_footer()

# Initialize synthetic session storage (Demo Mode) or local SQLite (Normal Mode)
demo_mode = is_demo_mode()
ensure_storage_ready()

hero(
    "Recruiter command center.",
    "Parse resumes, analyze roles, and surface top candidates with local semantic AI "
    "and transparent skill coverage. Every signal is explainable and stays on your device.",
    eyebrow="PUBLIC DEMO PLATFORM" if demo_mode else "LOCAL RECRUITMENT PLATFORM",
)

# ---------------------------------------------------------------------------
# Top-Level Platform Metrics (with Number Odometer)
# ---------------------------------------------------------------------------
candidates = load_candidates()
jobs = load_jobs()
history = load_match_history()

avg_score = (
    round(sum(h["final_match_score"] for h in history) / len(history), 1)
    if history
    else 0.0
)

storage_label = "Session profiles (demo)" if demo_mode else "Profiles in SQLite"
metric_cards([
    {"label": "Saved candidates", "value": len(candidates), "caption": storage_label},
    {"label": "Open roles", "value": len(jobs), "caption": "Analyzed job descriptions"},
    {"label": "Matches run", "value": len(history), "caption": "Session evaluations" if demo_mode else "Persisted evaluations"},
    {
        "label": "Average match score",
        "value": f"{avg_score:.1f}" if history else "—",
        "suffix": "/ 100" if history else None,
        "caption_html": score_badge(avg_score) if history else "",
        "caption": "" if history else "No evaluations yet",
        "variant": "featured" if history else "",
    },
])

tab_parser, tab_candidates, tab_history = st.tabs([
    "Resume parser",
    f"Candidate profiles ({len(candidates)})",
    f"Match history ({len(history)})",
])

# ---------------------------------------------------------------------------
# TAB 1: Resume Parser & Upload (Milestone 1 + SQLite Persistence)
# ---------------------------------------------------------------------------
with tab_parser:
    section("Upload and parse candidate resume", "MODULE 01 · PDF PARSER")
    step_indicator(
        ["Upload PDF", "Extract & save"],
        active_index=1 if st.session_state.get("parsed_resume") else 0,
    )

    col_up, col_meta = st.columns([3, 2])
    with col_up:
        uploaded_file = st.file_uploader("Resume PDF file *", type=["pdf"])
    with col_meta:
        candidate_name_input = st.text_input(
            "Candidate name (optional)",
            value="",
            placeholder="Defaults to filename if blank",
            max_chars=120,
        )
        st.caption(
            "Text-based PDFs only (max 5 MB, 15 pages; OCR is not included). Parsing runs locally in memory "
            + ("and stays in your browser session only." if demo_mode else "and extracts contact details plus technical and starter skills.")
        )

    if st.button("Extract & save resume", type="primary", disabled=uploaded_file is None):
        with st.status("Parsing resume PDF locally...", expanded=False) as status:
            try:
                result = parse_resume(uploaded_file.getvalue())
            except ValueError as error:
                status.update(label="Could not parse PDF", state="error")
                st.error(str(error))
                push_toast(str(error), kind="error", title="PARSE ERROR")
            except Exception:
                status.update(label="Unexpected PDF error", state="error")
                msg = "Something went wrong while reading this PDF. Please try another file."
                st.error(msg)
                push_toast(msg, kind="error", title="PARSE ERROR")
            else:
                combined_skills = list(result["skills"])
                seen = {s.lower() for s in combined_skills}
                for skill in _find_skills(result["text"]):
                    if skill.lower() not in seen:
                        combined_skills.append(skill)
                        seen.add(skill.lower())

                inferred_name = (
                    candidate_name_input.strip()
                    or uploaded_file.name.rsplit(".", 1)[0].replace("_", " ").title()
                )

                cand_id = add_candidate(
                    name=inferred_name,
                    extracted_text=result["text"],
                    skills=combined_skills,
                    email=result["email"],
                    phone=result["phone"],
                )
                shown_email = mask_email(result["email"]) if demo_mode else result["email"]
                shown_phone = mask_phone(result["phone"]) if demo_mode else result["phone"]

                st.session_state["parsed_resume"] = {
                    "id": cand_id,
                    "name": inferred_name,
                    "extracted_text": result["text"],
                    "text": result["text"],
                    "email": shown_email,
                    "phone": shown_phone,
                    "skills": combined_skills,
                }
                saved_where = "in this session only" if demo_mode else f"candidate #{cand_id}"
                status.update(label=f"Processed {saved_where}", state="complete")
                push_toast(
                    f"Processed {inferred_name} with {len(combined_skills)} detected skills"
                    + (" (session only)." if demo_mode else "."),
                    kind="success",
                    title="RESUME PROCESSED" if demo_mode else "RESUME SAVED",
                )

                success_banner(
                    (
                        "Resume extracted temporarily in your session only (not saved to shared database)."
                        if demo_mode
                        else "Resume extracted and saved to SQLite."
                    ),
                    f"Candidate ID #{cand_id} · {len(combined_skills)} skills detected",
                )
                metric_cards([
                    {"label": "Candidate", "value": inferred_name, "variant": "meta"},
                    {"label": "Email", "value": shown_email or "Not detected", "variant": "meta"},
                    {"label": "Phone", "value": shown_phone or "Not detected", "variant": "meta"},
                ])

                section("Detected skills", f"{len(combined_skills)} found")
                skill_chips(combined_skills, "match", "No skills from the dictionary were detected.")

                with st.expander("View extracted resume text"):
                    st.text_area("Extracted text", value=result["text"], height=260, label_visibility="collapsed")

# ---------------------------------------------------------------------------
# TAB 2: Saved Candidate Profiles (Avatar Fan-out + Search Expand + Popover)
# ---------------------------------------------------------------------------
with tab_candidates:
    latest_candidates = load_candidates()
    c_head, c_pop = st.columns([4, 1])
    with c_head:
        section("Saved candidate profiles", f"{len(latest_candidates)} total")
    with c_pop:
        st.write("")
        with st.popover("Actions", width="stretch"):
            st.caption(
                f"{len(latest_candidates)} "
                + ("session demo profiles (contact PII masked)." if demo_mode else "candidate profiles stored locally.")
            )
            if latest_candidates:
                cand_export_df = sanitize_dataframe_for_csv(
                    pd.DataFrame([
                        {
                            "ID": c["id"],
                            "Candidate Name": c["name"],
                            "Email": c["email"] or "",
                            "Phone": c["phone"] or "",
                            "Skills": ", ".join(c["skills"]),
                            "Saved At": c["created_at"],
                        }
                        for c in latest_candidates
                    ])
                )
                st.download_button(
                    label="Export profiles CSV",
                    data=cand_export_df.to_csv(index=False),
                    file_name="hirematch_candidates.csv",
                    mime="text/csv",
                    key="dl_candidates_csv",
                    width="stretch",
                )
            else:
                st.caption("Upload or add a candidate first.")

    if not latest_candidates:
        empty_state(
            "No candidate profiles saved yet.",
            "Upload a text-based PDF in the Resume parser tab or add a candidate manually below.",
        )
    else:
        avatar_fanout(latest_candidates, label="Saved talent pool")
        cand_query = st.text_input(
            "Search candidates",
            value="",
            placeholder="Filter by name, email, or skill...",
            key="cand_search",
            max_chars=120,
            label_visibility="collapsed",
        )
        q = cand_query.strip().lower()
        filtered_candidates = (
            [
                c for c in latest_candidates
                if q in c["name"].lower()
                or q in (c["email"] or "").lower()
                or any(q in s.lower() for s in c["skills"])
            ]
            if q
            else latest_candidates
        )
        if q:
            st.caption(f"Showing {len(filtered_candidates)} of {len(latest_candidates)} candidates matching '{cand_query}'.")

        if not filtered_candidates:
            empty_state(
                "No candidates match your filter.",
                "Try clearing the search term or searching by another name or technical skill.",
            )
        else:
            cand_df = pd.DataFrame([
                {
                    "ID": c["id"],
                    "Candidate Name": c["name"],
                    "Email": c["email"] or "N/A",
                    "Phone": c["phone"] or "N/A",
                    "Skills Count": len(c["skills"]),
                    "Detected Skills": ", ".join(c["skills"]),
                    "Saved At": c["created_at"],
                }
                for c in filtered_candidates
            ])
            st.dataframe(cand_df, width="stretch", hide_index=True)

    with st.expander("Add candidate profile manually"):
        with st.form("manual_candidate_form"):
            fc1, fc2 = st.columns(2)
            with fc1:
                m_name = st.text_input("Candidate name *", placeholder="e.g. Priya Sharma", max_chars=120)
                m_email = st.text_input("Email", placeholder="priya@example.com", max_chars=120)
            with fc2:
                m_phone = st.text_input("Phone", placeholder="+1 555-0100", max_chars=40)
                m_skills = st.text_input("Skills (comma-separated)", value="Python, SQL, Pandas", max_chars=500)
            m_text = st.text_area(
                "Resume summary / text *",
                height=120,
                max_chars=20000,
                placeholder="Paste experience summary and project highlights...",
            )
            st.caption("* Required fields")
            btn_label = "Add candidate to session (demo)" if demo_mode else "Save candidate to database"
            if st.form_submit_button(btn_label, type="primary"):
                if not m_name.strip() or not m_text.strip():
                    st.error("Please provide both a Candidate Name and Resume Text.")
                else:
                    skills_list = [s.strip() for s in m_skills.split(",") if s.strip()]
                    add_candidate(m_name, m_text, skills_list, m_email or None, m_phone or None)
                    push_toast(
                        f"Added candidate '{m_name}' "
                        + ("to your session only." if demo_mode else "to SQLite."),
                        kind="success",
                        title="PROFILE SAVED",
                    )
                    st.rerun()

# ---------------------------------------------------------------------------
# TAB 3: Saved Match History Lookup & CSV Export
# ---------------------------------------------------------------------------
with tab_history:
    latest_history = load_match_history()
    head_left, head_right = st.columns([4, 1])
    with head_left:
        section("Saved match history", f"{len(latest_history)} records")
    with head_right:
        st.write("")
        with st.popover("Export & info", width="stretch"):
            st.caption(f"{len(latest_history)} persisted evaluations.")
            if latest_history:
                csv_data = convert_results_to_csv(latest_history)
                st.download_button(
                    label="Export history CSV",
                    data=csv_data,
                    file_name="hirematch_match_history.csv",
                    mime="text/csv",
                    key="dl_history_csv",
                    width="stretch",
                )

    if not latest_history:
        empty_state(
            "No match history recorded yet.",
            "Run a single match, multi-job evaluation, or candidate leaderboard on the AI Matching page.",
        )
    else:
        hist_query = st.text_input(
            "Search match history",
            value="",
            placeholder="Filter by candidate name or job title...",
            key="hist_search",
            max_chars=120,
            label_visibility="collapsed",
        )
        hq = hist_query.strip().lower()
        filtered_history = (
            [
                h for h in latest_history
                if hq in h["candidate_name"].lower() or hq in h["job_title"].lower()
            ]
            if hq
            else latest_history
        )
        if hq:
            st.caption(f"Showing {len(filtered_history)} of {len(latest_history)} records matching '{hist_query}'.")

        if not filtered_history:
            empty_state(
                "No match records match your filter.",
                "Clear the search query or try another candidate or job title.",
            )
        else:
            hist_df = pd.DataFrame([
                {
                    "Match ID": h["id"],
                    "Candidate": h["candidate_name"],
                    "Job Title": h["job_title"],
                    "Final Score": h["final_match_score"],
                    "Semantic (%)": h["semantic_similarity_score"],
                    "Required Skills (%)": h["required_skill_coverage"],
                    "Preferred Skills (%)": h["preferred_skill_coverage"],
                    "Matched Required": ", ".join(h["matched_required_skills"]),
                    "Missing Required": ", ".join(h["missing_required_skills"]),
                    "Timestamp": h["created_at"],
                }
                for h in filtered_history
            ])
            st.dataframe(
                hist_df,
                width="stretch",
                hide_index=True,
                column_config={
                    "Final Score": st.column_config.ProgressColumn(
                        "Final Score", min_value=0, max_value=100, format="%.1f"
                    ),
                },
            )

render_toasts()
