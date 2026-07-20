import json
import os
import re
import tempfile
from pathlib import Path

from flask import Flask, jsonify, render_template, request
from pypdf import PdfReader

try:
    from openai import OpenAI
except ImportError:  # Keeps the app usable before optional AI deps are installed.
    OpenAI = None


app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf"}


CORE_SKILLS = {
    "python",
    "java",
    "javascript",
    "typescript",
    "sql",
    "html",
    "css",
    "react",
    "node",
    "flask",
    "django",
    "fastapi",
    "aws",
    "azure",
    "docker",
    "kubernetes",
    "git",
    "machine learning",
    "data analysis",
    "rest api",
    "llm",
    "openai",
    "gemini",
}


def is_pdf(filename):
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


def extract_pdf_text(file_storage):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
        file_storage.save(temp_file.name)
        temp_path = temp_file.name

    try:
        reader = PdfReader(temp_path)
        pages = []
        for page in reader.pages:
            pages.append(page.extract_text() or "")
        text = "\n".join(pages).strip()
    finally:
        os.unlink(temp_path)

    return normalize_text(text)


def normalize_text(text):
    return re.sub(r"\s+", " ", text or "").strip()


def keyword_hits(text, keywords):
    lowered = text.lower()
    hits = []
    for skill in keywords:
        pattern = r"(?<![a-z0-9+#.-])" + re.escape(skill) + r"(?![a-z0-9+#.-])"
        if re.search(pattern, lowered):
            hits.append(skill)
    return sorted(hits)


def heuristic_analysis(text):
    words = re.findall(r"[A-Za-z0-9+#.-]+", text)
    word_count = len(words)
    skills_found = keyword_hits(text, CORE_SKILLS)
    has_metrics = bool(
        re.search(r"\b\d+%|\b\d+\s*percent\b|\$\d+|\b\d+\+?\s+(users|clients|projects|requests|tickets|hours)\b", text, re.I)
    )

    strengths = []
    weaknesses = []

    if skills_found:
        strengths.append(f"Shows evidence of relevant technical skills: {', '.join(skills_found[:8])}.")
    else:
        weaknesses.append("Technical skills are not easy to identify from the resume text.")

    if has_metrics:
        strengths.append("Includes measurable impact, which helps recruiters and ATS systems understand outcomes.")
    else:
        weaknesses.append("Add quantified achievements such as percentages, scale, revenue, users, or time saved.")

    if re.search(r"\b(led|built|improved|created|designed|automated|optimized|developed)\b", text, re.I):
        strengths.append("Uses action-oriented language to describe work.")
    else:
        weaknesses.append("Use stronger action verbs to make experience bullets more outcome-focused.")

    if word_count < 250:
        weaknesses.append("The resume text appears short; add more project detail, tools, and business impact.")
    elif word_count > 900:
        weaknesses.append("The resume may be too long for quick screening; tighten repeated or low-impact bullets.")
    else:
        strengths.append("Resume length looks reasonable for an initial ATS scan.")

    missing = sorted(CORE_SKILLS - set(skills_found))[:8]
    ats_score = min(
        95,
        35
        + min(len(skills_found), 10) * 4
        + (15 if has_metrics else 0)
        + (10 if re.search(r"\b(project|experience|education|skills)\b", text, re.I) else 0)
        + (10 if 250 <= word_count <= 900 else 0),
    )

    return normalize_analysis({
        "source": "local heuristic fallback",
        "ats_score": ats_score,
        "strengths": strengths[:5],
        "weaknesses": weaknesses[:5],
        "missing_skills": missing,
        "improved_summary": build_summary(text, skills_found),
        "resume_text_preview": text[:1400],
    })


def build_summary(text, skills_found):
    skills = ", ".join(skills_found[:6]) if skills_found else "software development, problem solving, and project delivery"
    return (
        "Results-oriented candidate with experience across "
        f"{skills}. Brings a practical record of building, improving, and delivering technical work, "
        "with a focus on measurable impact, clear collaboration, and continuous learning."
    )


def normalize_analysis(result):
    strengths = result.get("strengths") or []
    weaknesses = result.get("weaknesses") or []
    missing_skills = result.get("missing_skills") or []

    default_weaknesses = [
        "Add more role-specific keywords from the job description.",
        "Include measurable impact in bullets, such as percentages, scale, or time saved.",
        "Make the professional summary more targeted to the exact role.",
    ]
    for weakness in default_weaknesses:
        if len(weaknesses) >= 3:
            break
        if weakness not in weaknesses:
            weaknesses.append(weakness)

    default_strengths = [
        "Resume contains enough readable content for a structured review.",
        "The current draft gives a base that can be optimized for ATS matching.",
    ]
    for strength in default_strengths:
        if len(strengths) >= 2:
            break
        if strength not in strengths:
            strengths.append(strength)

    if not missing_skills:
        missing_skills = ["role keywords", "metrics", "tools", "certifications", "leadership"]

    score = int(result.get("ats_score") or 0)
    return {
        "source": result.get("source", "Analysis"),
        "ats_score": max(0, min(score, 100)),
        "strengths": strengths[:5],
        "weaknesses": weaknesses[:5],
        "missing_skills": missing_skills[:8],
        "improved_summary": result.get("improved_summary") or build_summary("", []),
        "resume_text_preview": result.get("resume_text_preview", ""),
    }


def openai_analysis(text):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or OpenAI is None:
        return None

    client = OpenAI(api_key=api_key)
    prompt = f"""
You are an expert resume reviewer and ATS optimization assistant.
Analyze this resume text and return strict JSON with:
ats_score: integer from 0 to 100
strengths: array of 3-5 concise strings
weaknesses: array of 3-5 concise strings
missing_skills: array of 5-8 relevant skills or keywords
improved_summary: a polished 2-3 sentence professional summary

Resume text:
{text[:12000]}
"""

    response = client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        messages=[
            {"role": "system", "content": "Return only valid JSON. Do not use Markdown."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
    )

    content = response.choices[0].message.content
    parsed = json.loads(content)
    parsed["source"] = "OpenAI API"
    parsed["resume_text_preview"] = text[:1400]
    return normalize_analysis(parsed)


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/api/analyze")
def analyze_resume():
    if "resume" not in request.files:
        return jsonify({"error": "Upload a PDF resume first."}), 400

    resume = request.files["resume"]
    if not resume.filename or not is_pdf(resume.filename):
        return jsonify({"error": "Only PDF resumes are supported."}), 400

    try:
        text = extract_pdf_text(resume)
        if len(text) < 80:
            return jsonify({"error": "Could not extract enough readable text from this PDF."}), 422

        result = openai_analysis(text) or heuristic_analysis(text)
        return jsonify(result)
    except json.JSONDecodeError:
        fallback = heuristic_analysis(text)
        fallback["source"] = "local heuristic fallback after AI parsing issue"
        return jsonify(fallback)
    except Exception as exc:
        return jsonify({"error": f"Analysis failed: {exc}"}), 500


if __name__ == "__main__":
    app.run(debug=True)
