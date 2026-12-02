# AI Career Copilot

An AI-powered resume and job description matching web application built with **Flask**, **SQLAlchemy**, **Google Gemini API**, and a **TailAdmin (Tailwind CSS v4 + Alpine.js)** interface. Students and job seekers can paste or upload both a **Job Description** and a **Resume** (`.pdf`, `.docx`, `.jpg`, `.jpeg`, `.png`) to receive a structured ATS evaluation, actionable resume improvements, and tailored interview questions.

---

## What Problem Does It Solve?

Applying for jobs and internships often fails before a human recruiter ever reads a resume:

1. **Generic Resumes vs. Role-Specific ATS Screening**: Most candidates submit the same resume to every role, missing role-specific terminology, tools, and requirements that Applicant Tracking Systems (ATS) and hiring managers look for.
2. **Unhelpful or Vague Feedback**: Standard resume checkers only give surface-level formatting scores without explaining *why* a specific Job Description would reject the candidate or *exactly* what needs to change.
3. **Multi-Format Friction**: Job descriptions and resumes arrive in many formats—PDFs, Word documents, plain text, or even screenshots/photos of job postings and resumes. Manually retyping text slows down iteration.
4. **Disconnected Interview Prep**: Knowing your skill gaps is only half the battle; candidates also need to know which follow-up questions interviewers will ask about those gaps.

**AI Career Copilot** solves this by comparing a candidate's resume directly against a target Job Description in one workflow—accepting text, PDF, DOCX, or image uploads—and returning an honest, structured gap analysis, exact missing keywords, concrete edits, and likely interview questions, while saving every report to history so applicants can track improvements over time.

---

## How the Project Works (End-to-End Flow)

1. **Authentication & Session Management**: Users register via `/signup` and sign in via `/login` (backed by the `users` table in SQLAlchemy and Flask session cookies).
2. **Dual-Upload Input (`/dashboard`)**: The user provides both a **Job Description** and a **Resume**—either by pasting text or uploading `.pdf`, `.docx`, `.jpg`, `.jpeg`, or `.png` files.
3. **Unified Text Extraction (`extract_text_from_file` in `ai.py`)**:
   - **`.pdf`** files are parsed page-by-page using `PyPDF2.PdfReader`.
   - **`.docx`** files are parsed across both paragraphs and tables using `python-docx`.
   - **`.jpg` / `.jpeg` / `.png`** images are transcribed verbatim using **Google Gemini Vision** (`extract_text_from_image`).
4. **AI Match Evaluation (`analyze_resume` in `ai.py`)**: Both texts are sent to `google-genai` (`gemini-3.8-flash` with automatic fallback to `gemini-3.5-flash-lite` and `gemini-3.1-flash-lite`) using strict JSON output mode (`response_mime_type="application/json"`).
5. **Report Persistence & History (`/history`)**: Every successful evaluation stores `user_id`, `jd_text`, `resume_text`, and the serialized JSON `result` in the `reports` table (`models.Report`). Users can revisit `/history` to compare past scores and expand full breakdowns.

### Evaluation Breakdown Explained

| Field | What It Gives the Candidate |
| --- | --- |
| `match_score` | `0`–`100%` score estimating fit against the target Job Description |
| `rejection_reasons` | Concrete reasons an ATS or hiring manager would filter out the resume |
| `missing_keywords` | Specific skills, frameworks, tools, and terms present in the JD but absent from the resume |
| `required_changes` | Actionable, prioritized edits to tailor the resume for that role |
| `interview_questions` | Role-specific technical and behavioral questions targeting the candidate's gaps |

---

## Database Schema

Defined in `models.py` and initialized automatically via `Base.metadata.create_all` and `ensure_schema()` in `db.py`:

- **`users` (`User`)**: `id` (Primary Key), `email` (Unique), `password`
- **`reports` (`Report`)**: `id` (Primary Key), `user_id` (Foreign Key → `users.id`), `jd_text` (`Text`), `resume_text` (`Text`), `result` (`Text` JSON)

---

## Key Features

- **Dual-Upload Analyzer (`/dashboard`)**: Submit both a Job Description and a Resume by pasting text or uploading `.pdf`, `.docx`, `.jpg`, `.jpeg`, or `.png` files.
- **Unified Document Extraction (`ai.py`)**:
  - **PDF (`.pdf`)**: Text extraction via `PyPDF2.PdfReader`.
  - **Word (`.docx`)**: Paragraph and table cell extraction via `python-docx`.
  - **Images (`.jpg`, `.jpeg`, `.png`)**: Verbatim OCR transcription using **Google Gemini Vision** (`google-genai`).
- **Strict JSON AI Evaluation**: Compares the resume directly against the target Job Description and returns:
  - `match_score` (`0`–`100`%)
  - `rejection_reasons` (ATS / hiring-manager risk factors)
  - `missing_keywords` (skills, tools, and domain terms from the JD missing in the resume)
  - `required_changes` (actionable resume edits)
  - `interview_questions` (targeted technical & behavioral prep questions)
- **Automatic Model Fallback**: Targets `gemini-3.8-flash` (configurable via `GEMINI_MODEL`) with automatic fallback to `gemini-3.5-flash-lite` and `gemini-3.1-flash-lite` on temporary `503`/`429`/`404` responses.
- **Analysis History (`/history`)**: Saves every evaluation (`jd_text`, `resume_text`, and JSON `result`) to the database and displays expandable past reports.
- **User Authentication**: Session-based `/signup`, `/login`, `/forgot-password`, and `/logout` routes.
- **Modern TailAdmin UI**: Collapsible sidebar, persistent dark/light mode, KPI score summary tiles, keyword chips, and split-screen auth pages.

---

## Tech Stack

| Layer | Technologies |
| --- | --- |
| **Backend** | Python 3, Flask (`3.1.3`), Jinja2 (`3.1.6`), Werkzeug (`3.1.8`) |
| **AI & OCR** | Google Gemini API via `google-genai` (`3.6.1`) — `gemini-3.8-flash` / `gemini-3.5-flash-lite` / `gemini-3.1-flash-lite` |
| **Document Parsing** | `PyPDF2` (`3.0.1`), `python-docx` (`1.2.0`) |
| **Database & ORM** | SQLAlchemy (`2.0.52`), SQLite (default local `career_copilot.db`), MySQL / TiDB Cloud via `PyMySQL` (`1.2.0`) |
| **Environment Config** | `python-dotenv` (`1.2.4`) |
| **Frontend & UI** | TailAdmin design system (`ui_reference`), Tailwind CSS v4 (`@tailwindcss/browser@4`), Alpine.js (`3.14.8`), Outfit font, custom CSS (`static/style.css`) |

---

## Project Structure

```text
AI_Career_Coplit/
├── app.py                     # Flask application, routes, session auth, dual-upload handling
├── ai.py                      # PDF/DOCX/Gemini Vision extraction & analyze_resume(resume_text, jd_text)
├── db.py                      # SQLAlchemy engine, SessionLocal, Base, and schema check (ensure_schema)
├── models.py                  # ORM models: User (users) and Report (reports)
├── .env                       # Local environment variables (not committed)
├── .env.example               # Template environment variables
├── static/
│   └── style.css              # Custom TailAdmin utility styles & Outfit font import
├── templates/
│   ├── base.html              # TailAdmin sidebar/topbar & auth layout shell
│   ├── dashboard.html         # Dual-upload JD + Resume analyzer page
│   ├── history.html           # Expandable history of saved evaluations
│   ├── login.html             # Split-screen sign-in page
│   ├── signup.html            # Split-screen account registration page
│   ├── Forget_Password.html   # Split-screen password reset request page
│   ├── _analysis_breakdown.html # Shared macro rendering score, KPI tiles, and 5-part breakdown
│   └── _auth_cover.html       # Shared split-screen auth branding panel
└── ui_reference/              # TailAdmin Tailwind dashboard template reference
```

---

## Prerequisites & Installation

### 1. Prerequisites
- **Python 3.10+** (tested with virtual environment `.venv`)
- **Google Gemini API Key** (from Google AI Studio)
- *(Optional)* **TiDB Cloud / MySQL** database URI if you do not want to use the default local SQLite database (`career_copilot.db`)

### 2. Setup Virtual Environment & Install Dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install Flask SQLAlchemy PyMySQL PyPDF2 python-docx python-dotenv google-genai
```

### 3. Configure Environment Variables

Copy `.env.example` to `.env` and fill in your credentials:

```env
SECRET_KEY=your-long-random-secret-key
GEMINI_API_KEY=your-gemini-api-key

# Optional: Override default model (defaults to gemini-3.8-flash)
# GEMINI_MODEL=gemini-3.8-flash

# Local SQLite (default) or TiDB Cloud / MySQL via PyMySQL:
# DATABASE_URL=mysql+pymysql://USER:PASSWORD@HOST:4000/test
# DB_SSL_CA=/path/to/isrgrootx1.pem
DATABASE_URL=sqlite:///career_copilot.db
```

### 4. Run the Application

```powershell
.\.venv\Scripts\python.exe app.py
```

Open your browser at **http://127.0.0.1:5000**:
1. Create an account on `/signup` (minimum 6-character password).
2. Sign in on `/login`.
3. Upload or paste a Job Description and Resume on `/dashboard` and click **Analyze Match**.
4. Review past evaluations on `/history`.

---

## Application Routes

| Route | Methods | Description |
| --- | --- | --- |
| `/` | `GET` | Redirects to `/dashboard` if signed in, otherwise `/login` |
| `/signup` | `GET`, `POST` | Registers a new user in `users` |
| `/login` | `GET`, `POST` | Authenticates user and starts Flask session |
| `/dashboard` | `GET`, `POST` | Dual-upload JD & Resume analyzer + stores report in `reports` |
| `/history` | `GET` | Lists saved reports for the signed-in user |
| `/forgot-password` | `GET`, `POST` | Checks user email for password reset flow |
| `/logout` | `GET` | Clears user session and redirects to `/login` |

---

## Team Work Contributors

- **SANJEEV KUMAR**
- **UJJAWAL KUMAR**
- **VISHAL ANAND**
- **SAKSHI MAHAJAN**
