# HireMatch AI — Complete Project Guide, Milestone Log, Design Decisions & Interview Prep

> **Purpose of this document:** This file is a complete, single-source-of-truth knowledge base for **HireMatch AI**. You can upload or paste it into any AI chatbot so it understands the entire codebase, walks you through every milestone and trial-and-error decision, quizzes you, or runs realistic mock technical interviews.

---

## 🤖 How to Use This File With a Chatbot

If you are pasting this file into ChatGPT / Gemini / Claude to learn or prep for an interview, paste this prompt right after attaching it:

> *"You are my technical tutor and mock interviewer. Read this `PROJECT_GUIDE.md` for my project **HireMatch AI**. Help me understand the project end-to-end, explain concepts in beginner-friendly language when I ask, quiz me on each milestone's design decisions and trade-offs, and conduct realistic recruiter/engineering mock interviews (from beginner to system design). Stick strictly to the facts in this document — don't invent features I didn't build."*

---

## 1. Project Overview & Interview Pitches

### What is HireMatch AI?
**HireMatch AI** is a **100% local, privacy-first AI recruitment decision-support platform** built in Python with Streamlit. It parses PDF resumes, analyzes job descriptions into structured required/preferred skill lists, matches candidates to jobs using **local transformer embeddings + explicit skill coverage**, ranks candidates/jobs, stores everything in **SQLite**, visualizes pool analytics, provides side-by-side comparison, and exports results to CSV.

### Real-World Constraints That Shaped Every Decision
- **Hardware:** Windows laptop with **8 GB RAM**, CPU-only (no GPU).
- **Budget:** **\$0 / free & local tools only** — no paid LLM APIs (OpenAI, Anthropic, etc.) and no cloud databases.
- **Privacy & Ethics:** Candidate resumes contain PII (emails, phone numbers, career history). Processing everything locally ensures **no resume ever leaves the device**. Scores are explicitly framed as **decision-support**, never automated hiring/rejection.
- **Developer Goal:** Modular, readable, beginner-friendly Python with clean separation of concerns (UI in `app.py` / `pages/`, business logic in `src/`, tests in `tests/`).

### 30-Second Elevator Pitch (For Interviews)
> *"I built HireMatch AI, a fully local AI recruitment decision-support platform running on an 8 GB RAM CPU-only machine with zero paid APIs. It parses text-based PDF resumes with PyMuPDF, analyzes job descriptions using regex and a 33-skill canonical alias taxonomy, and matches candidates using a hybrid score: 60% semantic similarity from a lazily loaded `all-MiniLM-L6-v2` Sentence Transformer and 40% explicit skill coverage (30% required, 10% preferred). Recruiters get single matching, multi-job matching, candidate leaderboards, pool analytics charts, side-by-side comparisons, SQLite persistence, and CSV exports — all covered by 21 pytest unit tests."*

### 2-Minute Deep Pitch (When They Ask "Walk Me Through Your Project")
1. **Problem:** Keyword-only ATS tools miss relevant candidates who phrase skills differently (e.g., *"containerization"* vs *"Docker"*, *"API development"* vs *"FastAPI"*), while sending resumes to cloud LLM APIs costs money and raises privacy concerns.
2. **Solution:** A hybrid matching engine running locally on CPU combining **semantic similarity** (understanding meaning via 384-dimensional vector embeddings) with **explicit skill coverage** (transparent required vs. preferred skill checklists) so recruiters get both accuracy *and* explainability.
3. **Architecture:** Clean 3-layer separation — `src/` (pure Python business logic), `app.py` + `pages/` (Streamlit multi-page UI with a shared custom CSS theme module), and `tests/` (`pytest` suite covering parsing, analysis, matching, ranking, SQLite, and CSV export).
4. **Engineering Discipline:** Lazy model loading with offline-cache-first fallback for 8 GB RAM, parameterized SQL queries, HTML escaping (`html.escape`) for XSS safety in custom Streamlit cards, `.gitignore` rules keeping `.db` and resume data out of Git, and WCAG contrast verification during UI redesign.

---

## 2. Tech Stack & Complete File Map

### Tech Stack (and *Why* Each Tool Was Chosen)

| Layer | Tool / Library | Role in HireMatch AI | Why This Over Alternatives? |
| :--- | :--- | :--- | :--- |
| **UI / Frontend** | `streamlit` (v1.67.0) | Multi-page recruiter dashboard, forms, charts, file upload, CSV download | Much faster to iterate than React/Flask for a Python ML app; native multi-page routing via `pages/` |
| **PDF Parsing** | `pymupdf` (imported as `fitz`) | Extracts selectable text from PDF byte streams in memory | Very fast, lightweight C-backed library; handles in-memory `bytes` cleanly without temp files |
| **Job Analysis** | Python `re` (Regex) | Canonical skill alias matching & required/preferred section splitting | Deterministic, zero RAM overhead, instant execution, no hallucination unlike an LLM |
| **Embeddings / NLP** | `sentence-transformers` (`all-MiniLM-L6-v2`) | Converts resume/JD text into 384-d semantic vectors | Small (~80–90 MB weights), fast on CPU, free & local, strong semantic quality vs. larger BERT models |
| **Math / Similarity** | `numpy`, `scikit-learn` | Vector shaping, `cosine_similarity`, score clipping | Industry-standard, lightweight, already familiar to ML interviewers |
| **Persistence** | Python built-in `sqlite3` | Local relational DB (`data/hirematch.db`) for candidates, jobs, match history | Zero setup, zero server process, zero cost, built into Python stdlib, fits 8 GB RAM easily |
| **Data & Export** | `pandas` | DataFrames for Streamlit tables/charts and CSV export | Clean `df.to_csv(index=False)` and native integration with `st.dataframe` / `st.bar_chart` |
| **Testing** | `pytest` | Automated unit & integration tests (21 tests across 4 files) | Concise assertions, `tmp_path` fixture for isolated SQLite testing |

### Directory Structure

```text
HireMatch-AI/
├── app.py                              # Main hub: Recruiter Dashboard, Resume Parser, Profiles, Match History
├── pages/
│   ├── 2_Job_Management.py             # Analyze JD, edit skills, save to JSON + SQLite, view saved jobs
│   ├── 3_AI_Matching.py                # 3 tabs: Single Match, Multi-Job Match, Candidate Leaderboard
│   ├── 4_Candidate_Analytics.py        # 4 bar charts: scores, tiers, component breakdown, skill gaps
│   └── 5_Candidate_Comparison.py       # Side-by-side cards, recruiter summaries, skill matrix, CSV export
├── src/
│   ├── __init__.py                     # Marks src as a Python package
│   ├── resume_parser.py                # Milestone 1: PDF extraction + email/phone/starter skills regex
│   ├── job_analyzer.py                 # Milestone 2: 33 canonical skills, aliases, section parser, title parser
│   ├── matching_engine.py              # Milestones 3–5: MiniLM embeddings, cosine sim, scoring, ranking
│   ├── database.py                     # Milestones 6–11: SQLite CRUD, seeding, Pandas CSV export
│   └── ui_theme.py                     # Shared minimalist CSS theme, HTML cards/chips/badges/panels
├── tests/
│   ├── test_resume_parser.py           # 5 tests (in-memory PDF generation via PyMuPDF)
│   ├── test_job_analyzer.py            # 5 tests (aliases, sections, boundaries, title inference)
│   ├── test_matching_engine.py         # 8 tests (similarity, coverage, weights, multi-job, ranking)
│   └── test_database.py                # 3 tests (SQLite CRUD with tmp_path, CSV export, idempotent seeding)
├── data/
│   ├── hirematch.db                    # Local SQLite database (ignored by Git for privacy)
│   └── jobs/
│       └── sample_ml_engineer_job.json # Example saved job description JSON
├── sample_resumes/
│   └── .gitkeep                        # Placeholder directory for local test resumes
├── .streamlit/
│   └── config.toml                     # Native Streamlit base theme (dark minimalist slate + sky accent)
├── pytest.ini                          # pythonpath = . and -p no:cacheprovider
├── requirements.txt                    # 7 dependencies
├── .gitignore                          # Excludes .venv, caches, data/*.db, data/resumes/, secrets
├── README.md                           # Portfolio documentation
└── PROJECT_GUIDE.md                    # This document
```

### Key Function Inventory (Quick Lookup)

- **`src/resume_parser.py`**
  - `SKILLS` — 13 starter skills (`Python`, `Java`, `JavaScript`, `SQL`, `Machine Learning`, `Data Analysis`, `Pandas`, `Scikit-learn`, `Excel`, `Communication`, `Project Management`, `Git`, `AWS`).
  - `EMAIL_PATTERN`, `PHONE_PATTERN` — compiled regex patterns.
  - `extract_text_from_pdf(pdf_bytes: bytes) -> str` — validates non-empty, opens PDF from stream, rejects corrupt or image-only PDFs with `ValueError`.
  - `parse_resume(pdf_bytes: bytes) -> dict[str, Any]` — returns `{"text", "email", "phone", "skills"}`.

- **`src/job_analyzer.py`**
  - `SKILL_ALIASES` — dictionary of **33 canonical skills** mapping to common aliases (e.g., `"Scikit-learn": ["Scikit-learn", "Scikit learn", "sklearn"]`, `"Kubernetes": ["Kubernetes", "K8s"]`, `"C++": ["C++", "C plus plus"]`, `"REST APIs": [...]`).
  - `_find_skills(text: str) -> list[str]` — case-insensitive regex lookup using custom lookarounds `(?<![A-Za-z0-9])...(?![A-Za-z0-9])`.
  - `extract_job_title(description, supplied_title="") -> str` — prefers user-supplied title; otherwise checks leading `Job Title:` / `Position:` / `Role:` lines.
  - `_section_spans(description, kind) -> list[tuple[int, int]]` — identifies character spans under required/preferred headings.
  - `extract_required_skills(description) -> list[str]` & `extract_preferred_skills(description) -> list[str]`.
  - `analyze_job_description(description, job_title="") -> dict[str, Any]` — returns `{"job_title", "required_skills", "preferred_skills", "job_description", "total_detected_skills"}`.

- **`src/matching_engine.py`**
  - `MODEL_NAME = "all-MiniLM-L6-v2"` & module-level cache `_EMBEDDING_MODEL = None`.
  - `load_embedding_model(model_name=MODEL_NAME)` — lazy load with `local_files_only=True` fallback to hub download.
  - `generate_embedding(text: str) -> np.ndarray` — returns 384-d vector (zeros of shape `(384,)` if empty/blank).
  - `calculate_semantic_similarity(resume_text, job_description) -> float` — cosine similarity clipped to `[0.0, 1.0]`.
  - `calculate_skill_coverage(candidate_skills, target_skills) -> tuple[list, list, float]` — case-insensitive set matching preserving target capitalization and order; returns `(matched, missing, coverage_percentage)`.
  - `calculate_match_score(semantic_sim, req_coverage, pref_coverage, has_preferred_skills=True) -> float` — weighted 0–100 score clipped to `[0.0, 100.0]`.
  - `match_candidate_to_job(candidate_data, job_data) -> dict` — orchestrates scoring and builds human-readable `explanation`.
  - `match_candidate_to_multiple_jobs(candidate_data, jobs_list) -> list[dict]` — sorts descending by `final_match_score`.
  - `rank_candidates_for_job(job_data, candidates_list) -> list[dict]` — sorts descending by `final_match_score`.

- **`src/database.py`**
  - `DEFAULT_DB_PATH = Path(__file__).resolve().parents[1] / "data" / "hirematch.db"`
  - `get_connection(db_path)`, `init_db(db_path)`
  - `save_candidate(...)`, `get_all_candidates(db_path)`
  - `save_job(...)`, `get_all_jobs(db_path)`
  - `save_match_result(candidate_name, job_title, match_result, db_path)`
  - `get_match_history(db_path)`
  - `seed_sample_data_if_empty(db_path)` — seeds 4 sample candidates & 2 sample jobs only if respective tables are empty.
  - `convert_results_to_csv(results) -> str` — builds a `pandas.DataFrame` and returns CSV text.

- **`src/ui_theme.py`**
  - `apply_theme()`, `sidebar_footer()`, `hero(...)`, `section(...)`, `metric_cards(...)`, `skill_chips(...)`, `panel(...)`, `score_tier(...)`, `badge(...)`, `score_badge(...)`, `_render(...)`.
  - Palette constants kept under original symbol names (`NAVY`, `DARK_BROWN`, `IVORY`, `CREAM`, `CAMEL`) mapped to the minimalist theme colors so pages didn't need import changes.

---

## 3. End-to-End Architecture & Data Flow

```text
  ┌─────────────────────────┐          ┌───────────────────────────┐
  │  Candidate Resume (PDF) │          │  Job Description (Text)   │
  └────────────┬────────────┘          └─────────────┬─────────────┘
               │                                     │
               ▼                                     ▼
  ┌─────────────────────────┐          ┌───────────────────────────┐
  │  src/resume_parser.py   │          │   src/job_analyzer.py     │
  │  - PyMuPDF text extract │          │  - Title extraction       │
  │  - Email / Phone regex  │          │  - 33-skill alias lookup  │
  │  - Starter skills (13)  │          │  - Req vs Pref sections   │
  └────────────┬────────────┘          └─────────────┬─────────────┘
               │ (+ _find_skills in app.py)          │ (recruiter review/edit)
               ▼                                     ▼
  ┌────────────────────────────────────────────────────────────────┐
  │             src/database.py  (data/hirematch.db)               │
  │   Tables: candidates  |  jobs (+ data/jobs/*.json)  |  history │
  └────────────────────────────┬───────────────────────────────────┘
                               │
                               ▼
  ┌────────────────────────────────────────────────────────────────┐
  │                    src/matching_engine.py                      │
  │   1. Lazy-load all-MiniLM-L6-v2 (384-d embeddings, local cache)│
  │   2. Cosine similarity (scikit-learn)  ──▶  60% (or 65%)       │
  │   3. Required skill coverage           ──▶  30% (or 35%)       │
  │   4. Preferred skill coverage          ──▶  10% (or 0%)        │
  │   5. Final score (0–100) + matched/missing + explanation       │
  └────────────────────────────┬───────────────────────────────────┘
                               │
          ┌────────────────────┼────────────────────┐
          ▼                    ▼                    ▼
  ┌──────────────┐    ┌────────────────┐    ┌───────────────┐
  │ Single /     │    │ Pool Analytics │    │ Side-by-Side  │
  │ Multi-Job /  │    │ (4 Bar Charts  │    │ Comparison &  │
  │ Leaderboard  │    │  & Gap Supply) │    │ Skill Matrix  │
  └──────┬───────┘    └───────┬────────┘    └───────┬───────┘
         └────────────────────┼─────────────────────┘
                              ▼
               ┌─────────────────────────────┐
               │ SQLite match_history + CSV  │
               │ Export via Pandas           │
               └─────────────────────────────┘
```

---

## 4. Step-by-Step Milestone Walkthrough (With Trial & Error!)

### Milestone 1 — PDF Resume Parser (`src/resume_parser.py` & `app.py`)
- **Goal:** Accept a text-based PDF resume upload, extract plain text, detect email/phone/skills, and handle bad files safely.
- **How It Was Built:**
  - Used `fitz.open(stream=pdf_bytes, filetype="pdf")` to read uploaded bytes straight in memory (no temp files left on disk).
  - Extracted text page-by-page (`page.get_text("text")`) and joined with `\n`.
  - Used compiled regexes for email and phone detection.
  - Matched a starter list of 13 skills using `(?<!\w)` / `(?!\w)` word-boundary lookarounds so `"Java"` never falsely matches `"JavaScript"`.
- **Design Decisions & Trade-offs:**
  - *Why PyMuPDF over `pypdf` or OCR (`pytesseract`)?* PyMuPDF is fast and accurate on digital PDFs without needing external system binaries (like Tesseract OCR). Scanned image-only PDFs return empty text, so we raise a clear `ValueError("No selectable text was found. This may be a scanned PDF; OCR is not included yet.")`.
  - *Why in-memory `bytes` instead of saving PDFs to disk?* Better privacy, simpler code, and cleaner unit tests.
  - *Why keep `SKILLS` small in `resume_parser.py`?* Beginner-friendly starting point. Later in `app.py`, when saving a parsed PDF, we **merge** `resume_parser.py`'s 13 starter skills with `job_analyzer._find_skills(text)` (33 skills) so the candidate profile gets both soft skills (`Communication`, `Excel`, `Project Management`) AND rich technical skills (`FastAPI`, `Docker`, `PyTorch`, etc.).
- **Trial & Error / Known Warning:**
  - `fitz` emits a `FutureWarning` in newer PyMuPDF versions: *"The `fitz` API is deprecated... Use `import pymupdf` instead."* We kept `import fitz` untouched during later milestones to avoid breaking existing Milestone 1 code, and it is a clear cleanup item to mention in interviews.
  - In `app.py`, unexpected exceptions are caught and turned into a friendly UI message so raw tracebacks aren't exposed to recruiters.
- **Testing:** `tests/test_resume_parser.py` generates **tiny in-memory PDFs** with PyMuPDF (`make_pdf`) — no external fixture files needed! Covers text extraction, email/phone/skills detection, invalid PDF bytes, empty/scanned PDF, and empty bytes (`b""`).

---

### Milestone 2 — Job Description Analyzer (`src/job_analyzer.py` & `pages/2_Job_Management.py`)
- **Goal:** Parse raw job descriptions into structured data: `job_title`, `required_skills`, `preferred_skills`, `job_description`, and `total_detected_skills`.
- **How It Was Built:**
  - Defined `SKILL_ALIASES` (33 canonical names → list of variations/aliases).
  - Wrote `_find_skills()` using regex lookarounds `(?<![A-Za-z0-9])` and `(?![A-Za-z0-9])`.
  - Wrote `_section_spans()` to detect headings ending with `:` matching keywords like `required`, `must-have`, `minimum qualifications` vs. `preferred`, `nice-to-have`, `bonus`, `desired`, slicing the text span until the next heading.
  - Default logic: skills under preferred headings → `preferred_skills`; skills under required headings (or unmarked anywhere else when not explicitly preferred) → `required_skills`.
  - In `pages/2_Job_Management.py`, recruiters can **review and edit** detected skills via `st.multiselect` and add custom comma-separated skills before saving (human-in-the-loop correction!).
- **Trial & Error / Why Regex Lookarounds Changed:**
  - Standard `\b` word boundaries **fail** on punctuation-heavy tech names like `C++` and `C#` because `+` and `#` are non-word characters (`\W`). Switching from `\b` to `(?<![A-Za-z0-9])` / `(?![A-Za-z0-9])` solved both `C++`/`C#` *and* the `"Java"` inside `"JavaScript"` bug!
  - Originally, skills were saved only as local JSON files in `data/jobs/*.json`. When SQLite was added (Milestones 6–11), `pages/2_Job_Management.py` was updated to save to **both** JSON and SQLite so Milestone 2 backwards compatibility stayed intact while newer pages read directly from SQLite.
- **Testing:** `tests/test_job_analyzer.py` (5 tests) verifies alias normalization (`PYTHON`, `sklearn`, `RESTful APIs`), required/preferred separation, avoiding `Java` inside `JavaScript`, title precedence (supplied title overrides heading), and preserving raw description text.

---

### Milestone 3 — AI Matching Engine (`src/matching_engine.py` & `pages/3_AI_Matching.py`)
- **Goal:** Combine semantic understanding (beyond exact keywords) with transparent explicit skill coverage into a single 0–100 score and recruiter explanation.
- **How It Was Built:**
  - **Lazy Model Loading:** `_EMBEDDING_MODEL = None` at module import time; `SentenceTransformer("all-MiniLM-L6-v2")` is only loaded on the first call to `generate_embedding()`, respecting 8 GB RAM limits and keeping startup instant.
  - **Embeddings & Cosine Similarity:** Encodes resume text and job description into 384-d NumPy vectors, reshapes to `(1, -1)` for scikit-learn's `cosine_similarity`, and clips the float to `[0.0, 1.0]`.
  - **Skill Coverage:** Case-insensitive set intersection/difference (`cand_lower` vs `target_lower`) while mapping matched/missing skills back to the job's original capitalization and order (`dict.fromkeys`).
  - **Weighted Formula:** 60% semantic similarity + 30% required skill coverage + 10% preferred skill coverage. If `preferred_skills` is empty, weights redistribute to **65% semantic / 35% required**.
  - **Structured Output:** Returns `final_match_score`, `semantic_similarity_score`, `required_skill_coverage`, `preferred_skill_coverage`, all 4 matched/missing skill lists, `has_preferred_skills`, and a plain-English `explanation`.
- **Trial & Error (Real Iterations We Went Through!):**
  1. **Hugging Face Network Retry Hang (Offline/Sandboxed Environment):** On first tests, `SentenceTransformer("all-MiniLM-L6-v2")` already had cached weights locally, *but* the Hugging Face client still tried calling the API (`GET .../additional_chat_templates`, `HEAD .../config.json`), hitting `[Errno 11001] getaddrinfo failed` and retrying 5× with exponential backoff (taking 30+ seconds per load!). **Fix:** Added a `try/except` in `load_embedding_model()` that tries `local_files_only=True` first and only falls back to downloading if the model isn't cached yet.
  2. **Interface & Design Evolution:** The codebase went through two iterations of `src/matching_engine.py`:
     - *Earlier draft:* Accepted raw `(resume_text, job_dict)` + optional injected `model=None` parameter, used `@lru_cache(maxsize=1)`, resolved aliases via `SKILL_ALIASES` inside matching, returned semantic similarity on a `0–100` scale, raised `ValueError` on empty inputs, and redistributed missing preferred weight as `2/3 : 1/3` (`66.7% : 33.3%`).
     - *Current version:* Accepts `(candidate_data: dict, job_data: dict)` (supports `extracted_text` OR `text`, and `skills` OR `technical_skills` keys), caches via global `_EMBEDDING_MODEL`, returns semantic similarity in `[0.0, 1.0]` from `calculate_semantic_similarity()` (multiplied by 100 in the final dict), returns `(matched, missing, coverage)` tuple from `calculate_skill_coverage()`, handles empty strings gracefully by returning `0.0` instead of crashing, and redistributes missing preferred weight as **65% / 35%** — keeping all functions simpler and decoupled from `job_analyzer.py`.
  3. **Duplicate Skills & Capitalization Preservation:** Early set operations lost original order and capitalization (e.g., turning `"Scikit-Learn"` into `"scikit-learn"`). Added `original_target_map` + `target_order = list(dict.fromkeys(...))` so outputs stay clean, deterministic, and duplicate-free.
  4. **Pytest Import & Cache Issues:**
     - Running `pytest.exe` directly failed with `ModuleNotFoundError: No module named 'src'` (unlike `python -m pytest`). **Fix:** Created `pytest.ini` with `pythonpath = .`.
     - `.pytest_cache` threw a Windows `PermissionDenied` error. **Fix:** Added `addopts = -p no:cacheprovider` in `pytest.ini`.
  5. **Fake Model vs Real Model in Tests:** The earlier test file used a deterministic `FakeEmbeddingModel` (fast, zero download), whereas the current `tests/test_matching_engine.py` tests against the real `all-MiniLM-L6-v2` model (proves real semantic behavior like `"FastAPI"` / `"Docker"` matching `"API development"` / `"containerization"` > 0.4, though it takes ~13s and requires cached weights). **Great interview talking point:** Explain the trade-off between **fast mocked unit tests** and **real-model integration tests**!
  6. **Session-state integration on `app.py`:** Initially `pages/3_AI_Matching.py` read pasted text or saved JSON files. To make live testing and demos frictionless, it evolved into a 3-tab dashboard with pre-filled sample profiles *plus* SQLite pool toggles for real saved candidates/jobs.

---

### Milestone 4 — Multi-Job Matching (`match_candidate_to_multiple_jobs`)
- **Goal:** Let a recruiter evaluate **one candidate against multiple open jobs** and see which role fits best.
- **How It Was Built:** Reuses `match_candidate_to_job()` inside a loop, attaches `"job_title"` to each result dict, and sorts descending with `results.sort(key=lambda x: x["final_match_score"], reverse=True)`. Returns `[]` safely if `jobs_list` is empty.
- **UI:** Tab 2 of `pages/3_AI_Matching.py` lets you switch between *"Default Tech Roles (3 Jobs)"* and *"Saved SQLite Jobs"*, displays ranked expanders (`#1` expanded by default), saves every result to SQLite, and offers CSV export.
- **Why Reuse `match_candidate_to_job`?** DRY principle (Don't Repeat Yourself) — any formula change automatically applies to single matching, multi-job matching, and candidate ranking.

---

### Milestone 5 — Candidate Ranking Leaderboard (`rank_candidates_for_job`)
- **Goal:** Rank **multiple candidates for one job opening** as a recruiter decision-support leaderboard.
- **How It Was Built:** Mirrors Milestone 4 — loops through `candidates_list`, calls `match_candidate_to_job()`, falls back across `name` → `candidate_name` → `f"Candidate #{idx}"`, and sorts descending by `final_match_score`.
- **UI:** Tab 3 of `pages/3_AI_Matching.py` lets recruiters pick *"Saved SQLite Candidates"* or *"Default Sample Candidates (3)"*, displays color-coded tier indicators (`🟢 >=70`, `🟡 40–69`, `🔴 <40`), persists evaluations to SQLite, exports CSV, and shows a **Responsible AI Reminder**.
- **Performance Note (Interview Gold):** Currently `rank_candidates_for_job` re-encodes `job_description` once per candidate. For 4–50 candidates on CPU that's fine; for 1,000+ candidates, caching/pre-computing the job embedding (and storing candidate embeddings in SQLite/FAISS) would cut runtime roughly in half for job encoding and massively for candidate pools.

---

### Milestones 6–11 — Persistence, Dashboard Hub, Analytics, Comparison & Export
These were grouped into one cohesive engineering block to complete the end-to-end recruiter platform:

- **SQLite Persistence (`src/database.py`):**
  - Built-in `sqlite3` database at `data/hirematch.db` with `conn.row_factory = sqlite3.Row` for readable column-name access.
  - 3 tables: `candidates`, `jobs`, and `match_history`.
  - Parameterized `?` placeholders on every `INSERT` (prevents SQL injection).
  - List fields (`skills`, `required_skills`, `matched_required_skills`, etc.) are serialized as JSON text (`*_json` columns) instead of creating 5 extra normalized join tables — simple, beginner-friendly, zero joins, perfect for a local portfolio app.
  - `seed_sample_data_if_empty()` inserts 4 sample candidates (`Charlie Brown`, `Bob Williams`, `Jane Doe`, `Alice Johnson`) and 2 sample jobs (`AI / Machine Learning Engineer`, `Python Backend Engineer`) **only** when tables are empty (idempotent).
  - Uses `tmp_path` in `tests/test_database.py` so unit tests **never pollute** the real `data/hirematch.db`.
- **Recruiter Dashboard Hub (`app.py`):**
  - Upgraded from a single PDF upload screen to a 3-tab command center (`Resume Parser`, `Candidate Profiles`, `Match History`) with 4 top-level KPI cards (`Saved Candidates`, `Open Roles`, `Matches Run`, `Average Match Score`), a manual candidate-entry form, `ProgressColumn` score bars in the match history table, and CSV download.
- **Job Management Upgrade (`pages/2_Job_Management.py`):**
  - Split into 2 tabs (`Analyze & Save New Job` and `Saved Job Descriptions`) and writes reviewed jobs to **both** `data/jobs/*.json` and SQLite.
- **Candidate Pool Analytics (`pages/4_Candidate_Analytics.py`):**
  - Computes pool metrics via `rank_candidates_for_job()` and displays **4 native Streamlit bar charts**:
    1. Final Match Score by Candidate
    2. Score Tier Distribution (`High 70–100`, `Moderate 40–69`, `Low <40`)
    3. Component Breakdown Across Candidates (`Semantic %`, `Required %`, `Preferred %`, unstacked)
    4. Required Skill Supply & Gap (`Counter` of how many candidates matched vs. missed each required skill)
  - Includes one-click *"Save Pool Evaluations to Match History"* and CSV export.
- **Side-by-Side Candidate Comparison (`pages/5_Candidate_Comparison.py`):**
  - Shortlist 2+ candidates with `st.multiselect` (defaulting to first 3).
  - Side-by-side ranked columns with medal badges (`🥇`, `🥈`, `🥉`), progress bars, skill chips, recruiter summary panels, a **Skill-by-Skill Coverage Matrix** (`✅ Yes` / `❌ No`), and CSV export.
- **CSV Export (`convert_results_to_csv`):**
  - Converts any list of single-match, multi-job, ranking, history, analytics, or comparison dicts into a clean CSV string with `pandas.DataFrame.to_csv(index=False)` and serves it via `st.download_button(mime="text/csv")`.

---

### Milestone 12 — Final Testing, Documentation & GitHub Readiness
- **Full Regression Testing:** Ran `pytest -v` across all 4 modules — **21 passed, 1 warning** (`fitz` deprecation warning).
- **Privacy-First `.gitignore`:** Added rules excluding `.venv/`, `__pycache__/`, `.pytest_cache/`, `data/*.db`, `data/*.sqlite`, `data/*.sqlite3`, `data/resumes/`, `.env`, `.streamlit/secrets.toml`, and OS/IDE artifacts.
- **Portfolio `README.md`:** Documented features, weighted scoring formula, directory tree, PowerShell setup/run commands, and Responsible AI principles.

---

### Bonus Phase — Custom UI Redesign & Minimalist Palette Overhaul (`.streamlit/config.toml` & `src/ui_theme.py`)
- **Goal:** Upgrade default Streamlit styling to a sleek, modern SaaS look without adding external dependencies or web-font CDNs (100% local).
- **Trial & Error (4 Real Frontend Debugging Wins!):**
  1. **Streamlit CSS doesn't persist across pages:** Injecting `<style>` only in `app.py` fails on sub-pages. **Fix:** Created a shared `src/ui_theme.py` module; every page calls `apply_theme()` + `sidebar_footer()` right after `st.set_page_config()`.
  2. **Markdown 4-space indentation trap:** Streamlit's `st.markdown(..., unsafe_allow_html=True)` treats HTML lines indented by 4+ spaces (or separated by blank lines) as literal **code blocks** instead of rendered HTML! **Fix:** Wrote `_render(markup)` which strips indentation and blank lines into a compact single line before calling `st.markdown`.
  3. **Security / XSS safety:** Dynamic user text (candidate names, skills, emails) injected into custom HTML cards could break markup or execute script tags. **Fix:** Passed every user-supplied string through `html.escape()`.
  4. **WCAG Contrast Audit:** During the first luxury theme (**Navy `#1C2E4A`**, **Ivory `#F5F0E6`**, **Camel `#C19A6B`**, **Dark Brown `#49352A`**, **Cream `#E8DCC8`**), running a luminance contrast script caught that Dark Brown on Camel was **4.44:1** (slightly below the **4.5:1 WCAG AA** threshold for normal text). **Fix:** Introduced `--hm-ink: #2E2119`, raising contrast to **6.01:1 (AA)**.
  5. **Minimalist Palette Switch (Final Theme):** Switched `.streamlit/config.toml` and `src/ui_theme.py` to an aesthetic minimalist dark slate palette while keeping **all** existing layout helpers and symbol names intact (`NAVY`, `DARK_BROWN`, `IVORY`, `CREAM`, `CAMEL` remained as variable names so none of the 5 pages needed import edits!):
     - Canvas: `#0B0F19` (Deep Obsidian Slate)
     - Surfaces / Sidebar / Inputs: `#111827` / `#1E293B` (Elevated Slate)
     - Primary Text: `#F8FAFC` (Crisp Alabaster)
     - Secondary Text: `#94A3B8` (Cool Muted Slate)
     - Accent: `#38BDF8` (Sky-Cyan) & `#818CF8` (Soft Indigo)
     - Semantic Status Pills: Emerald (`#6EE7B7`), Amber (`#FCD34D`), Coral (`#FCA5A5`)

---

## 5. Deep-Dive: The Matching Formula & Edge Cases

### Default Formula (When Preferred Skills Are Present)
$$\text{Final Score} = (0.60 \times \text{Semantic\%}) + (0.30 \times \text{Required Coverage\%}) + (0.10 \times \text{Preferred Coverage\%})$$

### Fallback Formula (When `preferred_skills` Is Empty)
$$\text{Final Score} = (0.65 \times \text{Semantic\%}) + (0.35 \times \text{Required Coverage\%})$$

*Why 60/30/10?*
- **Semantic similarity (60%)** is the largest weight because it captures context, experience descriptions, and synonyms (e.g., *"built RESTful services"* matching *"API engineering"*).
- **Required skill coverage (30%)** ensures must-have technical tools aren't drowned out by fluent writing alone.
- **Preferred skill coverage (10%)** acts as a gentle tie-breaker for bonus skills without punishing strong candidates who lack a "nice-to-have".
- **Why clip cosine similarity to `[0.0, 1.0]`?** Mathematically cosine similarity ranges from `-1.0` to `1.0`, and floating-point arithmetic can produce `1.0000002` or `-0.0001`. Clipping guarantees the score stays clean on a `0–100` scale.

### Worked Example
Suppose a candidate matches:
- Semantic similarity = `0.80` → `80.0%`
- Required skills: 2 of 3 matched → `66.67%`
- Preferred skills: 1 of 1 matched → `100.0%`

$$\text{Score} = (80.0 \times 0.60) + (66.67 \times 0.30) + (100.0 \times 0.10) = 48.0 + 20.0 + 10.0 = \mathbf{78.0 / 100}$$

### Edge Cases (Know These Cold for Interviews!)
| Edge Case | What Current Code Does | Why / Trade-off |
| :--- | :--- | :--- |
| Empty resume or empty JD text | `generate_embedding` returns zero vector; `calculate_semantic_similarity` returns `0.0` | Graceful degradation instead of throwing an uncaught exception |
| Job has **no** preferred skills | `has_prefs = False`, `pref_cov = 0.0`, weights become `0.65 / 0.35` | Candidate can still reach 100/100 |
| Job has **no** required skills | `calculate_skill_coverage([], ...)` returns `([], [], 100.0)` | Vacuously true (0 missing skills), **but** note the subtle quirk: `match_candidate_to_job({}, {})` returns **`35.0`** (`0 * 0.65 + 100 * 0.35`)! Worth flagging honestly in interviews as a refinement opportunity |
| Case mismatch (`"python"` vs `"Python"`, `"Scikit-Learn"` vs `"Scikit-learn"`) | Handled by `.strip().lower()` normalization | Original target capitalization is preserved in output |
| Duplicate skills in input lists | Deduplicated via sets & `dict.fromkeys` | Prevents inflating coverage above 100% |
| Out-of-bounds score inputs | Clipped via `np.clip(score, 0.0, 100.0)` | Guarantees valid `[0, 100]` display for `st.progress` |
| Alias mismatch inside `matching_engine.py` (e.g., candidate has `"sklearn"`, job has `"Scikit-learn"`) | **Not** alias-resolved in current `calculate_skill_coverage` (exact case-insensitive match only) | Honest known gap! `job_analyzer.py` resolves aliases when extracting, so jobs/resumes parsed through it match cleanly; manual comma-separated inputs require matching names |

---

## 6. Database Schema (`data/hirematch.db`)

```sql
CREATE TABLE IF NOT EXISTS candidates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    extracted_text TEXT NOT NULL,
    skills_json TEXT NOT NULL,       -- JSON array, e.g. '["Python", "Docker"]'
    created_at TEXT NOT NULL         -- ISO 8601 timestamp with timezone
);

CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_title TEXT NOT NULL,
    job_description TEXT NOT NULL,
    required_skills_json TEXT NOT NULL,
    preferred_skills_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS match_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    candidate_name TEXT NOT NULL,
    job_title TEXT NOT NULL,
    final_match_score REAL NOT NULL,
    semantic_similarity_score REAL NOT NULL,
    required_skill_coverage REAL NOT NULL,
    preferred_skill_coverage REAL NOT NULL,
    matched_required_skills_json TEXT NOT NULL,
    missing_required_skills_json TEXT NOT NULL,
    matched_preferred_skills_json TEXT NOT NULL,
    missing_preferred_skills_json TEXT NOT NULL,
    explanation TEXT NOT NULL,
    created_at TEXT NOT NULL
);
```

### Schema Design Trade-off (Common Interview Question)
- **Current choice:** Denormalized `match_history` storing `candidate_name` & `job_title` strings + JSON skill lists (no foreign keys).
  - *Pros:* Dead simple to query, displays historical snapshots accurately even if a job is later changed, zero JOIN complexity, fast local prototyping.
  - *Cons (what you'd change for production):* Add `candidate_id` / `job_id` foreign keys, normalize skills into `skills` + `candidate_skills` / `job_skills` join tables (for fast SQL filtering like *"find all candidates who know Docker"*), add indexes, and store pickled/BLOB embeddings so you never re-encode unchanged text.

---

## 7. Automated Test Suite (21 Passing Tests)

Run command: `.\.venv\Scripts\pytest.exe -v` (config in `pytest.ini`: `pythonpath = .`, `addopts = -p no:cacheprovider`).

| Test File | # Tests | What It Verifies |
| :--- | :---: | :--- |
| `tests/test_resume_parser.py` | 5 | PDF text extraction, email/phone/skills parsing, invalid PDF error, empty/scanned PDF error, empty bytes error (uses in-memory PyMuPDF PDFs) |
| `tests/test_job_analyzer.py` | 5 | Alias/case-insensitive extraction, required vs. preferred section separation, avoiding `"Java"` inside `"JavaScript"`, title precedence, preserving raw description |
| `tests/test_matching_engine.py` | 8 | Real MiniLM semantic similarity range & relevance (`> 0.4`), empty text returning `0.0`, partial/full coverage (`66.67%`), empty target (`100.0%`), 60/30/10 & 65/35 weights, comprehensive output keys, multi-job sorting, candidate leaderboard sorting |
| `tests/test_database.py` | 3 | SQLite candidate & job round-trip (`tmp_path`), match history persistence + Pandas CSV export, idempotent sample data seeding |
| **Total** | **21** | **All 21 passing** (1 `FutureWarning` from `fitz` deprecation) |

---

## 8. Honest Limitations & Future Roadmap

Mentioning limitations proactively shows **senior engineering maturity**:
1. **Scanned PDFs:** No OCR yet (`pytesseract` / `EasyOCR` would solve this).
2. **Alias normalization in manual matching inputs:** Calling `SKILL_ALIASES` inside `calculate_skill_coverage()` would let `"sklearn"` match `"Scikit-learn"` even when typed manually.
3. **Empty `required_skills` quirk:** Treating `0` required skills as `0%` (or redistributing weight to semantic similarity) would prevent `match_candidate_to_job({}, {})` from returning `35.0`.
4. **Deprecated `fitz` import:** Should migrate `import fitz` → `import pymupdf` to remove the warning.
5. **No embedding caching on disk / vector DB:** Computing embeddings on the fly works for small pools; caching embeddings in SQLite or using **FAISS / ChromaDB** scales to thousands of resumes.
6. **Bi-encoder vs. Cross-encoder / Chunking:** `all-MiniLM-L6-v2` truncates inputs beyond ~256 tokens (roughly ~200 words). Long multi-page resumes lose later sections unless chunked!
7. **Streamlit state & CRUD:** No delete/edit buttons yet for saved SQLite records, and `pages/3_AI_Matching.py` re-saves a match row every time the button is clicked.
8. **Production readiness:** Add `st.cache_resource` (or FastAPI backend + React frontend), user auth, PostgreSQL + `pgvector`, encryption at rest for PII, Alembic migrations, Docker, and CI (GitHub Actions running `pytest` with a mocked embedding model for speed).
9. **Fairness & Bias:** Even without protected attributes (name, gender, age), semantic embeddings can encode proxy biases (e.g., university names, phrasing style). Add blind-screening redaction and periodic fairness audits before real hiring use.

---

## 9. Interview Q&A Bank (Practice With Your Chatbot!)

### A. Project & Architecture Questions

**Q1: Why did you choose a hybrid scoring formula instead of pure semantic similarity OR pure keyword matching?**
> Keyword matching is brittle (misses *"containerization"* when looking for *"Docker"*), while pure semantic similarity is a black box (two unrelated roles talking about "building scalable software" can still get moderate similarity, and recruiters need to know *which* required skills are missing). Combining **60% semantic similarity** with **30% required** and **10% preferred** skill coverage gives both meaning-based matching and transparent, auditable evidence.

**Q2: Why did you separate `src/`, `pages/`, and `tests/`?**
> Separation of concerns. All core logic in `src/` has zero Streamlit dependency, so it can be unit-tested cleanly with `pytest`, reused across multiple Streamlit pages (`app.py`, `3_AI_Matching.py`, `4_Candidate_Analytics.py`, `5_Candidate_Comparison.py`), or later wrapped in a FastAPI REST API without rewriting the engine.

**Q3: Why not use OpenAI / GPT-4 / Gemini API to score resumes?**
> Three reasons: (1) **Cost** — project constraint required 100% free local tools; (2) **Privacy** — resumes contain PII (emails, phones, employment history) and shouldn't leave the user's device; (3) **Determinism & Explainability** — a mathematical weighted formula with cosine similarity produces reproducible scores, whereas LLM ratings can drift across runs.

**Q4: How did you handle an 8 GB RAM constraint?**
> Chose lightweight local tools: PyMuPDF instead of heavy OCR pipelines, regex taxonomy instead of a second NLP model, SQLite instead of running a separate DB server, and `all-MiniLM-L6-v2` (~80–90 MB) loaded **lazily** on first match and cached in memory (`_EMBEDDING_MODEL`), with `local_files_only=True` tried first so offline runs don't stall.

---

### B. NLP, Embeddings & Matching Engine Questions

**Q5: What is a sentence embedding, and how does `all-MiniLM-L6-v2` work at a high level?**
> It's a lightweight distilled Transformer (bi-encoder) that maps an entire text into a fixed **384-dimensional floating-point vector** where texts with similar *meaning* sit close together in vector space. Because it's trained with contrastive learning on sentence pairs, `"FastAPI API development"` and `"building REST APIs in Python"` produce vectors pointing in nearly the same direction.

**Q6: Why cosine similarity instead of Euclidean distance?**
> Cosine similarity measures the **angle** between two vectors ($\frac{A \cdot B}{\|A\|\|B\|}$), ignoring magnitude. That matters for resumes and job descriptions of different lengths — we care about whether they talk about the same *topics*, not just word count / vector norm.

**Q7: What is the difference between a bi-encoder (`all-MiniLM-L6-v2`) and a cross-encoder?**
> A **bi-encoder** embeds resume and job *separately*, so embeddings can be precomputed and compared cheaply via cosine similarity (great for retrieval/ranking many candidates). A **cross-encoder** feeds `[resume, job]` together into the model so every token attends to the other (higher accuracy, much slower). In production, you'd use a bi-encoder to retrieve the top 50 candidates and a cross-encoder to rerank the top 10.

**Q8: What is a weakness of `all-MiniLM-L6-v2` on full resumes?**
> Its maximum sequence length is **256 word-piece tokens**. A 2-page resume gets truncated at the end, meaning skills or projects near the bottom may be ignored by the embedding. Fix: **chunk** resumes into overlapping sections (or embed Experience, Skills, and Summary separately and pool/average or max-pool similarity).

**Q9: Why does your matching function clip similarity to `[0.0, 1.0]`?**
> Cosine similarity theoretically lies in `[-1, 1]`, and floating-point rounding can yield `1.0000001`. Clipping guarantees the percentage is always cleanly bounded between `0.0` and `100.0` so downstream UI components like `st.progress()` never throw range errors.

**Q10: How does weight redistribution work when a job has no preferred skills?**
> Normally weights are `0.60` (semantic), `0.30` (required), `0.10` (preferred). If `preferred_skills` is empty, `has_preferred_skills=False` switches weights to `0.65` (semantic) and `0.35` (required) so candidates aren't permanently capped at 90/100.

**Q11: Walk me through how `calculate_skill_coverage` avoids losing capitalization and duplicates.**
> We lowercase & strip inputs into sets (`cand_lower`, `target_lower`) for O(1) case-insensitive `intersection` and `difference`. Then we build `original_target_map` (lowercase → original casing) and `target_order = list(dict.fromkeys(...))` (preserves first-seen order while deduplicating), mapping matched/missing sets back cleanly.

**Q12: What is the time complexity of matching $N$ candidates against $M$ jobs?**
> Computing embeddings is $O(N + M)$ if cached, plus $O(N \times M \times d)$ for cosine similarities ($d = 384$). In the *current* uncached code, `rank_candidates_for_job` encodes the job once per candidate ($O(N)$ encodes for 1 job), which is a clear optimization point I'd improve first with caching.

---

### C. Resume Parser, Job Analyzer & Regex Questions

**Q13: Why did you write `(?<![A-Za-z0-9])` instead of `\b` in `job_analyzer.py`?**
> Because `\b` defines a word boundary between `\w` (`[A-Za-z0-9_]`) and `\W`. Skills like `C++` and `C#` end in non-word characters, so `r"\bC\+\+\b"` fails when followed by a space or comma! Lookarounds asserting "not preceded/followed by a letter or digit" correctly match `C++`, `C#`, and still prevent `"Java"` from matching inside `"JavaScript"`.

**Q14: What happens if a user uploads a scanned PDF resume (made from an image)?**
> `page.get_text("text")` returns an empty string. `extract_text_from_pdf()` strips it, sees it's empty, and raises a `ValueError` telling the user it may be a scanned PDF and OCR isn't included yet. It fails cleanly instead of silently scoring an empty string.

**Q15: How does `job_analyzer.py` separate required vs. preferred skills?**
> `_section_spans()` regex-matches headings ending in `:` containing keywords (`required`, `must-have`, `minimum qualifications` vs. `preferred`, `nice-to-have`, `bonus`, `desired`) and captures the character range from each heading until the next heading. Skills inside preferred spans go to `preferred_skills`; skills inside required spans — or mentioned outside any preferred heading — go to `required_skills`.

**Q16: Why allow recruiters to manually edit detected skills in `pages/2_Job_Management.py`?**
> Rule-based extraction can miss niche skills (e.g., `"Airflow"`, `"dbt"`, `"Terraform"`) or misclassify a skill mentioned in passing. Giving recruiters a `multiselect` + custom skill input implements **human-in-the-loop** verification before saving.

---

### D. Database, Security, UI & Testing Questions

**Q17: How did you prevent SQL injection in `src/database.py`?**
> Every SQL query uses **parameterized placeholders (`?`)** with a tuple of values rather than f-strings or string concatenation, so SQLite treats user input strictly as data, never executable SQL.

**Q18: Why did you store skills as JSON strings (`skills_json`) instead of separate tables?**
> For a local single-user portfolio app, storing JSON arrays keeps the schema down to 3 clean tables with zero JOINs, fast reads, and historical match snapshots that don't break if a job is updated later. For a multi-user production app needing SQL-level skill filtering/analytics, I would normalize into a many-to-many schema (`skills`, `candidate_skills`, `job_skills`).

**Q19: How did you prevent XSS / broken HTML when building custom metric cards in Streamlit?**
> Because `st.markdown(..., unsafe_allow_html=True)` renders raw HTML, any untrusted candidate name, email, or skill containing `<`, `>`, or `"` could break layout or inject scripts. Every dynamic string in `src/ui_theme.py` is sanitized with `html.escape()`.

**Q20: Tell me about a tricky bug you hit and how you debugged it.**
> Pick **any of these 3 real stories**!
> 1. **Offline Hugging Face Retry Hang:** Even with `all-MiniLM-L6-v2` cached locally, loading the model stalled for 30+ seconds retrying unreachable Hub API calls (`getaddrinfo failed`). Fixed by trying `local_files_only=True` first with a fallback download.
> 2. **Streamlit HTML-as-Code-Block Bug:** Multi-line HTML strings indented by 4+ spaces inside Python functions got rendered as raw `<code>` text by Markdown. Fixed with a `_render()` helper that strips indentation and blank lines.
> 3. **Pytest `ModuleNotFoundError` & Cache Permissions:** `pytest.exe` couldn't import `src` (only `python -m pytest` added CWD to `sys.path`), and `.pytest_cache` hit Windows permission errors. Fixed cleanly in `pytest.ini` (`pythonpath = .`, `addopts = -p no:cacheprovider`).
> 4. **WCAG Accessibility Fix:** Wrote a quick luminance contrast script for the initial luxury palette and discovered Dark Brown (`#49352A`) on Camel (`#C19A6B`) was `4.44:1` (just under AA's `4.5:1`). Added `--hm-ink: #2E2119` to raise it to `6.01:1`.

**Q21: How did you make sure database tests don't corrupt your real app data?**
> Every database function accepts an optional `db_path` parameter defaulting to `data/hirematch.db`. In `tests/test_database.py`, tests pass pytest's built-in `tmp_path / "test.db"` fixture so each test runs against a fresh isolated database that gets cleaned up automatically.

**Q22: If you wanted faster CI tests for `test_matching_engine.py`, how would you improve it?**
> Currently `test_matching_engine.py` loads the real `all-MiniLM-L6-v2` model (~13s). For fast CI without downloading weights, I would inject/monkeypatch a lightweight deterministic fake model (unit tests) and mark the real-model semantic test with `@pytest.mark.integration` so it runs separately.

---

### E. Responsible AI & System Design Questions

**Q23: What are the ethical / Responsible AI risks of an AI hiring tool, and how does HireMatch AI address them?**
> Automated screening risks amplifying bias and wrongly rejecting qualified people because of resume wording or formatting. HireMatch AI mitigates this by: (1) framing scores strictly as **decision-support** with visible UI reminders, (2) explaining every score transparently (no black-box "Reject"), (3) processing **no** protected attributes (age, gender, race), (4) keeping all PII 100% local on the recruiter's device and gitignoring `data/*.db`, and (5) noting that "missing" skills mean *"not detected in resume text"*, not proof the candidate lacks them.

**Q24: How would you scale HireMatch AI to 50,000 resumes and 500 concurrent recruiters?**
> 1. **Decouple UI & API:** Move `src/` logic behind a **FastAPI** service with a React/Next.js frontend.
> 2. **Database:** Replace SQLite with **PostgreSQL + `pgvector`** (or dedicated vector DB like Qdrant/FAISS) for HNSW approximate nearest-neighbor search.
> 3. **Async Parsing Pipeline:** Push uploaded PDFs to object storage (S3/GCS) and parse + embed asynchronously via a task queue (Celery/Redis or Cloud Tasks).
> 4. **Precomputed Embeddings & Two-Stage Ranking:** Embed each resume/job *once* on upload (with chunking). Stage 1: fast bi-encoder vector search retrieves top 100. Stage 2: cross-encoder reranks top 100 + exact alias-normalized skill coverage.
> 5. **Security & Compliance:** Auth/RBAC, TLS, encryption at rest, PII retention policies, audit logs, and bias testing.

---

## 10. Quick Glossary (Beginner-Friendly Definitions)

- **Embedding:** A list of numbers (here, 384 floats) representing the *meaning* of text so computers can compare similarity mathematically.
- **Cosine Similarity:** Measures the angle between two vectors (`1.0` = same direction/meaning, `0.0` = unrelated/perpendicular).
- **Bi-Encoder:** Model that turns two texts into vectors independently (fast for searching/ranking).
- **Lazy Loading:** Delaying loading a heavy resource (like an ML model) until the exact moment it is first needed, saving RAM and startup time.
- **Canonical Skill / Alias:** Mapping variants (`sklearn`, `Scikit learn`) to one standard name (`Scikit-learn`).
- **Lookaround Regex (`(?<!...)`, `(?!...)`):** Checks what sits immediately before/after a match *without* consuming characters — solves punctuation-ending names like `C++`.
- **Parameterized Query (`?`):** Passing SQL data separately from SQL syntax to prevent SQL injection.
- **Idempotent:** Safe to run multiple times without duplicating results (e.g., `seed_sample_data_if_empty()`).
- **XSS (Cross-Site Scripting) & `html.escape()`:** Converting `<`, `>`, `&`, `"` into harmless entities so user text cannot inject HTML/JS into the page.
- **WCAG AA Contrast:** Accessibility standard requiring at least **4.5:1** luminance contrast for normal text.
- **Fixture (`tmp_path`):** A pytest helper that creates a temporary folder unique to each test run.
- **Human-in-the-Loop:** Keeping a human (the recruiter) responsible for reviewing skills and making final hiring decisions.

---

## 11. Quick-Reference Cheat Sheet

| Fact | Value |
| :--- | :--- |
| **Embedding Model** | `sentence-transformers/all-MiniLM-L6-v2` (384-d vectors, CPU, local cache first) |
| **Default Score Weights** | `60%` Semantic · `30%` Required Skills · `10%` Preferred Skills |
| **No Preferred Skills Weights** | `65%` Semantic · `35%` Required Skills |
| **Starter Resume Parser Skills** | `13` (`src/resume_parser.py`) |
| **Job Analyzer Taxonomy** | `33` canonical skills with aliases (`src/job_analyzer.py`) |
| **Database** | SQLite (`data/hirematch.db`) — 3 tables: `candidates`, `jobs`, `match_history` |
| **Seeded Demo Data** | `4` candidates · `2` jobs (seeded idempotently if empty) |
| **UI Pages** | `5` total (`app.py` + `pages/2_*`, `3_*`, `4_*`, `5_*`) |
| **Minimalist Palette** | `#0B0F19` canvas · `#111827`/`#1E293B` surfaces · `#F8FAFC` text · `#94A3B8` muted · `#38BDF8` accent |
| **Unit Tests** | `21` passing (`5` parser + `5` analyzer + `8` matching + `3` database) |
| **Run Tests** | `.\.venv\Scripts\pytest.exe -v` |
| **Run App** | `.\.venv\Scripts\streamlit.exe run app.py` |
| **Score Tiers** | High / Strong: `70–100` · Moderate: `40–69` · Low: `<40` |
| **Dependencies** | `streamlit`, `pymupdf`, `pandas`, `scikit-learn`, `numpy`, `sentence-transformers`, `pytest` |
