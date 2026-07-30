"""
main.py
-------
FastAPI backend for the AI Resume Checker.

Exposes:
    POST /analyze  -> accepts a resume file + optional job description text,
                       returns a JSON analysis report.
    GET  /health    -> simple health check.

Run with:
    uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
"""

import os
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.analyzer import extract_text, generate_report

# Optional: OpenAI-powered qualitative suggestions (only runs if API key is set)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

app = FastAPI(title="AI Resume Checker API", version="1.0.0")

# Allow the React dev server (and any origin, for simplicity in a college project)
# to call this API. Tighten allow_origins in production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/analyze")
async def analyze(
    resume: UploadFile = File(...),
    jd_text: str = Form(default=""),
):
    if not resume.filename.lower().endswith((".pdf", ".docx", ".txt")):
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Please upload a PDF, DOCX, or TXT resume.",
        )

    raw_bytes = await resume.read()

    try:
        resume_text = extract_text(resume.filename, raw_bytes)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not read file: {e}")

    if not resume_text.strip():
        raise HTTPException(
            status_code=400,
            detail="No text could be extracted from this file. "
            "If it's a scanned/image-based PDF, try a text-based one instead.",
        )

    report = generate_report(resume_text, jd_text)

    # Optional: enrich feedback with an LLM suggestion if OPENAI_API_KEY is configured
    if OPENAI_API_KEY:
        try:
            report["ai_suggestion"] = _get_openai_suggestion(resume_text, jd_text)
        except Exception as e:
            report["ai_suggestion"] = f"(AI suggestion unavailable: {e})"

    return report


def _get_openai_suggestion(resume_text: str, jd_text: str) -> str:
    """Optional enrichment: ask an LLM for a short, qualitative suggestion.
    Only called if OPENAI_API_KEY is set in the environment."""
    from openai import OpenAI

    client = OpenAI(api_key=OPENAI_API_KEY)
    prompt = (
        "You are a career coach. In 2-3 sentences, give the most important "
        "improvement suggestion for this resume"
        + (" for the given job description." if jd_text.strip() else ".")
        + f"\n\nResume:\n{resume_text[:3000]}"
        + (f"\n\nJob description:\n{jd_text[:1500]}" if jd_text.strip() else "")
    )
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=150,
    )
    return response.choices[0].message.content.strip()
