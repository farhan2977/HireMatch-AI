# 🎯 HireMatch AI — Local AI Recruitment & Candidate Matching Platform

**HireMatch AI** is a privacy-first, 100% local AI recruitment decision-support platform built with Python, Streamlit, Sentence-Transformers, Scikit-learn, PyMuPDF, and SQLite. Designed to run smoothly on standard hardware (8 GB RAM, CPU-only, zero paid API keys), it parses PDF resumes, analyzes job descriptions using a canonical skill taxonomy, computes explainable semantic + skill-coverage match scores, ranks candidates and jobs, visualizes pool analytics, and supports side-by-side candidate comparison with CSV exports.

---

## ✨ Key Features (Milestones 1–12)

1. **📄 Resume Parser (`src/resume_parser.py` & `app.py`)**
   - Extracts selectable text from PDF resumes using PyMuPDF (`fitz`).
   - Detects candidate contact details (email, phone) and technical skills.
   - Gracefully rejects corrupted, empty, or scanned image-only PDFs with clear user feedback.

2. **💼 Job Description Analyzer (`src/job_analyzer.py` & `pages/2_Job_Management.py`)**
   - Rule-based extraction of job titles and 30+ canonical technical skills with alias resolution (e.g., `sklearn` → `Scikit-learn`, `K8s` → `Kubernetes`, `JS` → `JavaScript`).
   - Automatically separates **Required Skills** from **Preferred / Bonus Skills** using section-heading detection and word-boundary regexes (avoiding false positives such as matching `Java` inside `JavaScript`).

3. **⚡ AI Matching Engine (`src/matching_engine.py` & `pages/3_AI_Matching.py`)**
   - **Lazy Local Embedding Model:** Loads `sentence-transformers/all-MiniLM-L6-v2` lazily on first request and caches it in memory to respect 8 GB RAM limits.
   - **Transparent Weighted Scoring Formula (0–100 scale):**
     $$\text{Final Score} = 0.60 \times \text{Semantic Similarity} + 0.30 \times \text{Required Coverage} + 0.10 \times \text{Preferred Coverage}$$
   - **Proportional Weight Redistribution:** When a job description has no preferred skills, weights automatically adjust to **65% Semantic Similarity** and **35% Required Skill Coverage** so candidates can still achieve a full 100-point score.
   - **Multi-Job Matching & Candidate Leaderboard Ranking:** Match one candidate across multiple open roles (Milestone 4) or rank a pool of candidates for a target role (Milestone 5).

4. **🗄️ Local SQLite Persistence & CSV Export (`src/database.py`)**
   - Built-in `sqlite3` persistence (`data/hirematch.db`) storing candidate profiles, analyzed job descriptions, and timestamped match history.
   - One-click **CSV Export** across match history, leaderboards, analytics, and comparisons powered by `pandas`.

5. **📊 Candidate Pool Analytics & ⚖️ Side-by-Side Comparison (`pages/4_Candidate_Analytics.py` & `pages/5_Candidate_Comparison.py`)**
   - **Pool Analytics:** Bar charts for candidate match scores, score tier distributions (`High 70–100`, `Moderate 40–69`, `Low <40`), component breakdowns, and required skill supply/gap analysis.
   - **Candidate Comparison:** Side-by-side comparison cards and a **Skill-by-Skill Coverage Matrix** (`✅ Yes` / `❌ No`) for shortlisted candidates.

---

## 🏗️ Project Architecture

```text
HireMatch-AI/
├── app.py                          # Main Recruiter Dashboard Hub, Resume Parser & Match History
├── pages/
│   ├── 2_Job_Management.py         # Job Description Analyzer & SQLite/JSON Job Storage
│   ├── 3_AI_Matching.py            # Tabbed UI: Single Match, Multi-Job Match & Candidate Ranking
│   ├── 4_Candidate_Analytics.py    # Candidate Pool Charts & Skill Gap Analysis
│   └── 5_Candidate_Comparison.py   # Side-by-Side Shortlisted Candidate Comparison & Skill Matrix
├── src/
│   ├── __init__.py
│   ├── resume_parser.py            # Milestone 1: PDF text, email, phone & skill extraction
│   ├── job_analyzer.py             # Milestone 2: Canonical skill taxonomy & section parser
│   ├── matching_engine.py          # Milestones 3–5: Embeddings, cosine similarity & ranking
│   └── database.py                 # Milestones 6–11: SQLite CRUD persistence & Pandas CSV export
├── tests/
│   ├── test_resume_parser.py       # Unit tests for PDF parsing & validation errors
│   ├── test_job_analyzer.py        # Unit tests for skill aliases, sections & word boundaries
│   ├── test_matching_engine.py     # Unit tests for semantic similarity, scoring & ranking
│   └── test_database.py            # Unit tests for SQLite persistence & CSV export
├── data/
│   └── jobs/                       # Saved job description JSON files
├── sample_resumes/                 # Folder for sample PDF resumes
├── pytest.ini                      # Pytest configuration
├── requirements.txt                # Python package dependencies
└── README.md                       # Project documentation
```

---

## 🚀 Setup & Installation (Windows PowerShell)

### 1. Create and Activate Virtual Environment
```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

*(Note: If PowerShell execution policy blocks script activation, run `.\.venv\Scripts\python.exe` or `.\.venv\Scripts\streamlit.exe` directly.)*

### 2. Launch the Streamlit Application
```powershell
.\.venv\Scripts\streamlit.exe run app.py
```
Open the local URL shown in the terminal (typically `http://localhost:8501`). Use the left sidebar to switch between:
- **Recruiter Dashboard Hub (`app.py`)**
- **Job Management (`2_Job_Management.py`)**
- **AI Matching & Ranking (`3_AI_Matching.py`)**
- **Candidate Analytics (`4_Candidate_Analytics.py`)**
- **Candidate Comparison (`5_Candidate_Comparison.py`)**

### 3. Run the Automated Unit Test Suite
```powershell
.\.venv\Scripts\pytest.exe -v
```

---

## 🛡️ Responsible AI & Privacy Principles

- **Decision-Support Only:** Match scores and rankings measure textual similarity and explicit keyword overlap to assist human recruiters. They **must not** be used for automated hiring or rejection decisions.
- **No Protected Attribute Inference:** The matching engine evaluates only professional skills and job-relevant text.
- **100% Local Data Privacy:** All PDF parsing, vector embedding generation (`all-MiniLM-L6-v2`), and SQLite storage execute locally on your machine—no candidate resumes or PII are sent to external APIs.
