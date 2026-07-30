"""
analyzer.py
------------
Core AI/NLP engine for the Resume Checker backend.

Responsibilities:
1. Extract raw text from resumes (PDF, DOCX, TXT).
2. Extract skills / keywords using regex-based matching against a
   curated skills database (case-insensitive, word-boundary aware).
3. Compute a Resume <-> Job Description match score using TF-IDF + Cosine Similarity.
4. Run rule-based ATS (Applicant Tracking System) friendliness checks.
5. Combine everything into a final report with actionable feedback.
"""

import re
import io
import pdfplumber
import docx
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# ---------------------------------------------------------------------------
# Curated skills database (extend this list as needed).
# ---------------------------------------------------------------------------
SKILLS_DB = [
    # Programming languages
    "python", "java", "c++", "c", "javascript", "typescript", "sql", "r",
    "go", "rust", "kotlin", "swift", "php", "matlab",
    # Data / AI / ML
    "machine learning", "deep learning", "nlp", "natural language processing",
    "computer vision", "data analysis", "data science", "pandas", "numpy",
    "scikit-learn", "tensorflow", "pytorch", "keras", "opencv", "spacy",
    "power bi", "tableau", "excel", "statistics",
    # Web development
    "html", "css", "react", "node.js", "django", "flask", "next.js",
    "rest api", "graphql", "streamlit", "fastapi",
    # Databases / Cloud / DevOps
    "mysql", "postgresql", "mongodb", "firebase", "aws", "azure",
    "google cloud", "docker", "kubernetes", "git", "github", "ci/cd",
    "linux",
    # Soft / general
    "communication", "leadership", "teamwork", "problem solving",
    "project management", "agile", "scrum", "time management",
]

REQUIRED_SECTIONS = ["education", "experience", "skills", "projects"]

EMAIL_REGEX = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
PHONE_REGEX = r"(\+?\d{1,3}[-.\s]?)?\(?\d{3,4}\)?[-.\s]?\d{3}[-.\s]?\d{3,4}"
BULLET_CHARS = ("•", "-", "*", "▪", "◦")


# ---------------------------------------------------------------------------
# TEXT EXTRACTION
# ---------------------------------------------------------------------------
def extract_text(filename: str, raw_bytes: bytes) -> str:
    """Extract raw text from a resume file (PDF, DOCX, or TXT), given its
    filename (for extension detection) and raw bytes."""
    name = filename.lower()

    if name.endswith(".pdf"):
        text = ""
        with pdfplumber.open(io.BytesIO(raw_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        return text

    elif name.endswith(".docx"):
        doc = docx.Document(io.BytesIO(raw_bytes))
        return "\n".join(p.text for p in doc.paragraphs)

    elif name.endswith(".txt"):
        return raw_bytes.decode("utf-8", errors="ignore")

    else:
        raise ValueError("Unsupported file type. Please upload PDF, DOCX, or TXT.")


# ---------------------------------------------------------------------------
# SKILL EXTRACTION
# ---------------------------------------------------------------------------
def extract_skills(text: str) -> set:
    """Match skills from SKILLS_DB against text using word-boundary regex."""
    text_lower = text.lower()
    found = set()
    for skill in SKILLS_DB:
        pattern = r"\b" + re.escape(skill) + r"\b"
        if re.search(pattern, text_lower):
            found.add(skill)
    return found


# ---------------------------------------------------------------------------
# MATCH SCORE: Resume vs Job Description (TF-IDF + Cosine Similarity)
# ---------------------------------------------------------------------------
def compute_match_score(resume_text: str, jd_text: str) -> float:
    """Return a 0-100 similarity score between resume and job description."""
    if not jd_text.strip():
        return 0.0

    vectorizer = TfidfVectorizer(stop_words="english")
    tfidf_matrix = vectorizer.fit_transform([resume_text, jd_text])
    similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
    return round(similarity * 100, 2)


# ---------------------------------------------------------------------------
# ATS / FORMAT QUALITY CHECKS (rule-based)
# ---------------------------------------------------------------------------
def run_ats_checks(text: str) -> dict:
    text_lower = text.lower()
    word_count = len(text.split())

    missing_sections = [s for s in REQUIRED_SECTIONS if s not in text_lower]

    return {
        "sections_found": [s for s in REQUIRED_SECTIONS if s in text_lower],
        "missing_sections": missing_sections,
        "has_email": bool(re.search(EMAIL_REGEX, text)),
        "has_phone": bool(re.search(PHONE_REGEX, text)),
        "uses_bullets": any(b in text for b in BULLET_CHARS),
        "word_count": word_count,
        "length_ok": 300 <= word_count <= 1000,
    }


# ---------------------------------------------------------------------------
# FINAL REPORT
# ---------------------------------------------------------------------------
def generate_report(resume_text: str, jd_text: str = "") -> dict:
    resume_skills = extract_skills(resume_text)
    ats = run_ats_checks(resume_text)

    report = {
        "resume_skills": sorted(resume_skills),
        "ats_checks": ats,
    }

    ats_score = 0
    ats_score += 25 if not ats["missing_sections"] else 25 * (
        len(ats["sections_found"]) / len(REQUIRED_SECTIONS)
    )
    ats_score += 20 if ats["has_email"] else 0
    ats_score += 15 if ats["has_phone"] else 0
    ats_score += 20 if ats["uses_bullets"] else 0
    ats_score += 20 if ats["length_ok"] else 0
    report["ats_score"] = round(ats_score, 2)

    if jd_text.strip():
        jd_skills = extract_skills(jd_text)
        match_score = compute_match_score(resume_text, jd_text)
        missing_skills = sorted(jd_skills - resume_skills)

        report["jd_skills"] = sorted(jd_skills)
        report["match_score"] = match_score
        report["missing_skills"] = missing_skills
        report["overall_score"] = round(0.6 * match_score + 0.4 * report["ats_score"], 2)
    else:
        report["overall_score"] = report["ats_score"]

    feedback = []
    if ats["missing_sections"]:
        feedback.append(f"Add missing sections: {', '.join(ats['missing_sections']).title()}.")
    if not ats["has_email"]:
        feedback.append("Add a professional email address near the top of your resume.")
    if not ats["has_phone"]:
        feedback.append("Add a contact phone number.")
    if not ats["uses_bullets"]:
        feedback.append("Use bullet points to list achievements/responsibilities (ATS-friendly).")
    if not ats["length_ok"]:
        if ats["word_count"] < 300:
            feedback.append("Your resume looks too short — add more detail on projects/experience.")
        else:
            feedback.append("Your resume looks too long — try to keep it concise (1-2 pages).")
    if jd_text.strip() and report.get("missing_skills"):
        feedback.append(
            "Consider adding these job-relevant skills if you have them: "
            + ", ".join(report["missing_skills"][:10])
        )
    if not feedback:
        feedback.append("Great job! Your resume looks well-structured and ATS-friendly.")

    report["feedback"] = feedback
    return report
