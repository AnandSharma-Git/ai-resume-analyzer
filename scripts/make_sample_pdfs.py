from pathlib import Path
from textwrap import wrap


SAMPLES = {
    "strong_software_resume.pdf": """Aarav Sharma
Software Engineer

Summary
Python Flask React JavaScript SQL developer with experience building REST API platforms, data analysis dashboards, and OpenAI LLM integrations.

Experience
Built a Flask and React analytics dashboard used by 500 users and improved reporting speed by 42 percent.
Automated resume parsing workflows with Python, pypdf, REST API services, Git, Docker, and AWS deployment.
Led a project that reduced manual review time by 30 percent and improved data accuracy across client reports.

Skills
Python, Flask, JavaScript, React, SQL, REST API, Docker, Git, AWS, machine learning, OpenAI, LLM, HTML, CSS

Education
B.Tech Computer Science
Projects
AI Resume Analyzer, Data Analysis Dashboard, API Monitoring Tool""",
    "beginner_short_resume.pdf": """Neha Patel
Entry Level Developer

Summary
Learning Python, HTML, CSS, and JavaScript. Interested in web development and AI.

Projects
Created a simple portfolio website and a calculator app.

Education
B.Tech Computer Science

Skills
Python, HTML, CSS, JavaScript""",
    "generic_nontechnical_resume.pdf": """Rohan Mehta
Operations Associate

Summary
Reliable professional with experience coordinating schedules, preparing reports, supporting teams, and handling customer communication.

Experience
Managed office documentation and helped teams complete daily administrative work.
Prepared weekly status updates for managers and supported vendor communication.
Improved filing process for internal documents and maintained accurate records.

Skills
Communication, organization, Microsoft Office, scheduling, documentation, teamwork

Education
Bachelor of Commerce""",
}


def pdf_escape(text):
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_content(text):
    commands = ["BT", "/F1 11 Tf", "50 770 Td", "14 TL"]
    for raw_line in text.splitlines():
        lines = wrap(raw_line, width=88) or [""]
        for line in lines:
            commands.append(f"({pdf_escape(line)}) Tj")
            commands.append("T*")
    commands.append("ET")
    return "\n".join(commands).encode("latin-1")


def write_pdf(path, text):
    content = build_content(text)
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(content)).encode("ascii") + b" >>\nstream\n" + content + b"\nendstream",
    ]

    output = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(output))
        output.extend(f"{index} 0 obj\n".encode("ascii"))
        output.extend(obj)
        output.extend(b"\nendobj\n")

    xref_start = len(output)
    output.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    output.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    output.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_start}\n%%EOF\n".encode(
            "ascii"
        )
    )
    path.write_bytes(output)


def main():
    sample_dir = Path("samples")
    sample_dir.mkdir(exist_ok=True)
    for filename, text in SAMPLES.items():
        write_pdf(sample_dir / filename, text)
        print(sample_dir / filename)


if __name__ == "__main__":
    main()
