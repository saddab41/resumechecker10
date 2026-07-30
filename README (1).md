# AI Resume Checker

![Status](https://img.shields.io/badge/status-active-brightgreen)
![Frontend](https://img.shields.io/badge/frontend-React-61DAFB?logo=react&logoColor=black)
![Backend](https://img.shields.io/badge/backend-FastAPI-009688?logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/python-3.9%2B-blue?logo=python&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

A full-stack college project: upload a resume, optionally paste a job
description, and get back an instant **ATS-style analysis** — heuristic
formatting checks, keyword/skill extraction, a TF‑IDF job-match score, and an
optional OpenAI-generated suggestion.

- **Frontend:** React app (upload UI, results dashboard)
- **Backend:** FastAPI app (file upload, text extraction, heuristic ATS
  analysis, TF‑IDF job-match scoring, optional OpenAI suggestions)

---

## Table of Contents

- [Architecture](#architecture)
- [How a Request Flows](#how-a-request-flows)
- [Scoring Pipeline](#scoring-pipeline)
- [Quick Start](#quick-start)
- [How the AI/Analysis Works](#how-the-aianalysis-works)
- [Project Structure](#project-structure)
- [API Reference](#api-reference)

---

## Architecture

```mermaid
flowchart LR
    subgraph Client["🖥️ Frontend (React)"]
        UI[Upload UI]
        Results[Results Dashboard]
    end

    subgraph Server["⚙️ Backend (FastAPI)"]
        API["/analyze endpoint"]
        Health["/health endpoint"]
        Extract[Text Extraction<br/>pdfplumber / python-docx]
        Heuristics[ATS Heuristic Scoring]
        TFIDF[TF-IDF + Cosine Similarity<br/>scikit-learn]
        AI[Optional OpenAI<br/>Suggestion]
    end

    UI -- "POST resume + jd_text" --> API
    API --> Extract
    Extract --> Heuristics
    Extract --> TFIDF
    Heuristics --> AI
    TFIDF --> AI
    AI -- "JSON analysis report" --> Results
    UI -.-> Health
```

## How a Request Flows

```mermaid
sequenceDiagram
    actor User
    participant FE as React Frontend
    participant BE as FastAPI Backend
    participant NLP as Analyzer (analyzer.py)
    participant AI as OpenAI (optional)

    User->>FE: Upload resume (PDF/DOCX/TXT) + paste JD
    FE->>BE: POST /analyze (multipart form)
    BE->>NLP: Extract text from file
    NLP->>NLP: Run heuristic ATS checks
    NLP->>NLP: Compute TF-IDF resume↔JD similarity
    alt OPENAI_API_KEY is set
        NLP->>AI: Request qualitative suggestion
        AI-->>NLP: Suggestion text
    else No API key
        NLP-->>NLP: Skip AI enrichment
    end
    NLP-->>BE: Analysis report (JSON)
    BE-->>FE: 200 OK + report
    FE-->>User: Render score, gaps, suggestions
```

## Scoring Pipeline

```mermaid
flowchart TD
    A[Uploaded Resume] --> B{File Type?}
    B -->|PDF| C[pdfplumber]
    B -->|DOCX| D[python-docx]
    B -->|TXT| E[Read as plain text]
    C --> F[Raw Resume Text]
    D --> F
    E --> F

    F --> G[Regex Skill/Keyword Extraction]
    F --> H[Heuristic Checks:<br/>sections, contact info,<br/>bullet points, length]
    F --> I{Job Description<br/>provided?}
    I -- Yes --> J[TF-IDF Vectorize<br/>Resume + JD]
    J --> K[Cosine Similarity Score]
    I -- No --> L[Skip Match Score]

    G --> M[Compile Report]
    H --> M
    K --> M
    L --> M
    M --> N[Optional: OpenAI Suggestion]
    N --> O[Final JSON Report → Frontend]
```

---

## Quick Start

### Windows

**1) Backend**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1   # or .venv\Scripts\activate for cmd
pip install -r requirements.txt
# Optional: set OPENAI_API_KEY in environment or create a .env file based on .env.example
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**2) Frontend**
```powershell
cd frontend
npm install
npm start
```

### macOS/Linux

**1) Backend**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**2) Frontend**
```bash
cd frontend
npm install
npm start
```

### Notes

- The backend exposes `POST /analyze` — accepts a resume file (PDF/DOCX/TXT)
  and an optional `jd_text` form field, returns a JSON analysis report.
- The backend exposes `GET /health` as a simple status check.
- Set `OPENAI_API_KEY` (in `backend/.env`, copy from `.env.example`) to enable
  an extra AI-generated suggestion. Without it, the app still works fully
  using the built-in heuristic + TF-IDF analysis.
- Sample resume and job description text are in `sample_data/` for a quick
  demo.

---

## How the AI/Analysis Works

| Component            | Technique                                                             |
|-----------------------|------------------------------------------------------------------------|
| Skill extraction      | Regex-based keyword matching (case-insensitive, word-boundary aware)  |
| Resume–JD matching    | TF-IDF vectorization + Cosine Similarity (scikit-learn)                |
| ATS checks            | Rule-based heuristic scoring (sections, contact info, bullets, length)|
| Text extraction       | pdfplumber (PDF), python-docx (DOCX)                                   |
| Optional enrichment   | OpenAI chat completion for a qualitative suggestion                   |

## Project Structure

```
ai-resume-checker/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI app + /analyze endpoint
│   │   └── analyzer.py       # Core NLP/AI logic
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── public/index.html
│   ├── src/
│   │   ├── App.js            # Upload UI + results display
│   │   ├── App.css
│   │   └── index.js
│   └── package.json
├── sample_data/
│   ├── sample_resume.txt
│   └── sample_jd.txt
└── README.md
```

## API Reference

### `POST /analyze`

| Field       | Type   | Required | Description                                  |
|-------------|--------|----------|-----------------------------------------------|
| `file`      | file   | ✅       | Resume file (PDF, DOCX, or TXT)               |
| `jd_text`   | string | ❌       | Job description text for match scoring        |

**Response (200 OK):**
```json
{
  "ats_score": 78,
  "match_score": 0.64,
  "extracted_skills": ["python", "react", "sql"],
  "checks": {
    "has_contact_info": true,
    "has_bullet_points": true,
    "length_ok": true
  },
  "suggestion": "Consider quantifying your achievements with metrics..."
}
```

### `GET /health`

Simple liveness check — returns `{"status": "ok"}`.

---

> 💡 **Tip:** The Mermaid diagrams above render automatically on GitHub. If
> you're viewing this elsewhere and diagrams don't show, paste the code
> blocks into the [Mermaid Live Editor](https://mermaid.live).
