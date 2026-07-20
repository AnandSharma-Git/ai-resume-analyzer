# AI Resume Analyzer

A full-stack resume review app that uploads a PDF, extracts resume text, analyzes strengths and weaknesses, suggests missing skills, generates an improved professional summary, and estimates ATS readiness.

The project is designed to be interview-friendly: it demonstrates PDF parsing, prompt engineering, LLM API integration, response parsing, fallback logic, and a clean frontend report UI.

## Tech Stack

- Frontend: HTML, CSS, JavaScript
- Backend: Python + Flask
- PDF text extraction: pypdf
- Generative AI: OpenAI API when `OPENAI_API_KEY` is set
- Local fallback: deterministic heuristic analyzer for demos without an API key

## Features

- Upload PDF resumes through a drag-and-drop UI
- Extract and normalize text from PDF pages
- Analyze resume strengths and priority weaknesses
- Suggest missing ATS keywords and technical skills
- Generate a stronger professional summary
- Calculate an ATS score with score bands and report metrics
- Fall back to local analysis if no OpenAI key is configured

## Run Locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`.

Optional OpenAI mode:

```powershell
$env:OPENAI_API_KEY="your_api_key_here"
$env:OPENAI_MODEL="gpt-4o-mini"
python app.py
```

If `OPENAI_API_KEY` is not set, the app still works with the local heuristic analyzer.

## Test Plan

Generate the included sample PDFs:

```powershell
.\.venv\Scripts\python.exe scripts\make_sample_pdfs.py
```

Use different PDF resumes to verify the analyzer responds differently:

- Strong technical resume: should show higher ATS score, more strengths, and fewer basic keyword gaps.
- Short beginner resume: should flag limited detail, missing metrics, and missing role-specific skills.
- Non-technical or generic resume: should identify weak technical keyword coverage and suggest targeted skills.
- Scanned/image-only PDF: should return a readable extraction error because OCR is not included.

Backend smoke checks:

```powershell
.\.venv\Scripts\python.exe -m compileall app.py
.\.venv\Scripts\python.exe -c "from app import heuristic_analysis; print(heuristic_analysis('Python Flask developer built APIs and improved reporting by 30 percent for 500 users. Skills Experience Education Project ' * 8)['ats_score'])"
```

API checks can be run with generated sample PDFs or real resumes:

```powershell
curl.exe -F "resume=@samples\strong_software_resume.pdf" http://127.0.0.1:5000/api/analyze
```

Current sample results using the local fallback analyzer:

| Sample resume | Expected behavior | Observed ATS score |
| --- | --- | --- |
| `samples\strong_software_resume.pdf` | Strong technical keywords, measurable impact, higher score | 95 |
| `samples\beginner_short_resume.pdf` | Some skills, limited detail, medium score | 61 |
| `samples\generic_nontechnical_resume.pdf` | Weak technical keyword match, lower score | 45 |

Visual checks completed:

- Desktop page renders the upload hero, report area, and architecture section without horizontal overflow.
- Mobile viewport at 390px switches to one-column sections without horizontal overflow.
- Browser upload flow successfully renders score, score bar, counts, missing skills, strengths, and priority weaknesses.
- Browser console reported no errors or warnings during the UI test.

## Interview Talking Points

- Prompt engineering: The backend asks the model for strict JSON with ATS score, strengths, weaknesses, missing skills, and a rewritten summary.
- PDF extraction: The upload is saved temporarily, read with `pypdf`, normalized, and removed immediately.
- LLM integration: The app uses the OpenAI SDK when `OPENAI_API_KEY` exists.
- Response parsing: The backend parses model JSON and falls back gracefully if parsing fails.
- ATS scoring: The fallback score combines keyword coverage, resume structure, measurable impact, and length.

## Project Structure

```text
.
|-- app.py
|-- requirements.txt
|-- README.md
|-- static/
|   |-- script.js
|   `-- styles.css
`-- templates/
    `-- index.html
```
