"""Generate the sample resumes in test_data/resumes.

All people, companies' internal details and contact info here are made up.
Run from the project root:  python scripts/make_test_data.py
Needs reportlab + Pillow (see requirements-dev.txt).
"""
from __future__ import annotations

import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.pdfencrypt import StandardEncryption
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

OUT = Path(__file__).resolve().parent.parent / "test_data" / "resumes"

PRIYA = """Priya Sharma
priya.sharma@example.com | +91 98450 12345 | Bengaluru | linkedin.com/in/priya-sharma-dev

SUMMARY
Backend engineer with 5+ years building payment and order services in Python. Comfortable owning a service from design doc to on-call.

EXPERIENCE
Senior Software Engineer, Razorleaf Payments - Bengaluru
Jul 2022 - Present
- Built the settlement reconciliation service in Django and PostgreSQL, processing 1.2M transactions/day
- Reduced p95 API latency from 820ms to 210ms by adding Redis caching and fixing N+1 queries
- Migrated 14 services from EC2 VMs to Docker containers on Kubernetes (EKS) on AWS
- Set up GitHub Actions CI/CD with pytest; test coverage went from 38% to 81%
- Mentored 3 junior engineers and ran the team's design review

Software Engineer, CartNest - Pune
Jun 2019 - Jun 2022
- Designed REST APIs in FastAPI for the order management system used by 4,000+ sellers
- Wrote async workers with Celery and RabbitMQ for invoice generation
- Tuned PostgreSQL indexes and partitioned a 300M-row table, cutting report time by 70%

SKILLS
Languages: Python, SQL, Bash
Frameworks: Django, FastAPI, Celery
Data: PostgreSQL, Redis, Kafka
Cloud/DevOps: AWS, Docker, Kubernetes, GitHub Actions, Linux

EDUCATION
B.E. Computer Science, PES University, Bengaluru
2015 - 2019
"""

RAHUL = """Rahul Verma
rahul.verma@example.com | +91 99000 45678 | Gurugram

PROFESSIONAL SUMMARY
Data analyst with 3 years of experience turning messy sales and marketing data into dashboards that people actually use.

WORK EXPERIENCE
Data Analyst, Brightcart Retail
Aug 2023 - Present
- Built 12 Power BI dashboards for weekly business reviews used by 60+ managers
- Wrote SQL on Snowflake to automate the monthly cohort report, saving 2 days of manual work each month
- Ran A/B testing analysis for 9 pricing experiments using Python and Pandas

Business Analyst, Finlytics Consulting
Jul 2021 - Jul 2023
- Cleaned and reconciled vendor data in Advanced Excel (pivot tables, VLOOKUP, Power Query)
- Presented findings to client stakeholders every fortnight

SKILLS
SQL, Excel, Power BI, Tableau, Python, Pandas, Statistics, Snowflake

EDUCATION
B.Com (Hons), Shri Ram College of Commerce, Delhi
2018 - 2021

CERTIFICATIONS
Google Data Analytics Professional Certificate
"""

SNEHA_LEFT = """Sneha Iyer
ML Engineer
sneha.iyer@example.com
+91 90080 77881
Chennai

SKILLS
Python, SQL, PyTorch,
LLMs, RAG, LangChain,
FastAPI, Docker, AWS,
Streamlit, Git, React

EDUCATION
M.Tech, Data Science
IIIT Hyderabad
2019 - 2021

CERTIFICATIONS
AWS Certified Cloud
Practitioner
"""

SNEHA_RIGHT = """EXPERIENCE
ML Engineer, Lumen Health AI
Mar 2023 - Present
- Built a RAG assistant with LangChain and
  pgvector that answers clinicians' policy
  questions; cut support tickets by 35%
- Shipped prompt engineering eval harness
  that caught 40+ regressions before release
- Deployed FastAPI services in Docker on AWS
- Ran weekly calls with hospital IT teams to
  scope integrations with their EHR systems

Associate Engineer, DataSutra
Aug 2021 - Feb 2023
- Trained PyTorch text classifiers for
  support ticket routing (F1 0.71 -> 0.86)
- Wrote SQL pipelines to clean 5M records
- Built Streamlit tools for the ops team

PROJECTS
Resume Screener (side project)
- LLM-based resume parser using OpenAI API
  and a Streamlit front end
"""

ARJUN = """Arjun Mehta
arjun.mehta@example.com | +91 97411 22334 | github.com/arjun-builds

OBJECTIVE
Final-year CS student looking for a full-stack or backend role.

EDUCATION
B.Tech Computer Science, VIT Vellore
2022 - 2026  |  CGPA 8.4

INTERNSHIP
Software Engineering Intern, QuickKart
May 2025 - Jul 2025
- Built React components for the seller dashboard and fixed 25+ UI bugs
- Wrote Node.js and Express APIs backed by MongoDB

PROJECTS
CampusConnect - React, Node.js, MongoDB
- Event discovery app for college clubs, used by 1,500+ students
StockSense - Python, Flask, scikit-learn
- Predicts next-day stock direction with a random forest; 58% accuracy on backtest

SKILLS
JavaScript, React, Node.js, Express.js, MongoDB, Python, Flask, Git, HTML, CSS, Java, Data Structures

ACHIEVEMENTS
- Finalist, Smart India Hackathon 2024
"""

NO_HEADINGS = """Karthik Rao - karthik.rao@example.com - +91 98860 55443

I have been working as a Java developer for about six years. At Infocraft (Jan 2019 - Dec 2022) I built Spring Boot microservices on Azure and worked with MySQL and Kafka. Since Jan 2023 I have been at Nimbus Bank - Present, where I lead a team of four building REST APIs and setting up Jenkins pipelines. I am comfortable with Docker and some Kubernetes, and I have used Python for scripting.
"""

JD_AS_RESUME = """Senior Backend Engineer

We are looking for a backend engineer to join our payments team. You will design and build REST APIs and own services end to end.

Responsibilities
- Build services in Python and Django
- Work with PostgreSQL and Redis

Requirements
- 4+ years of experience
- AWS, Docker, Kubernetes

Nice to have
- Kafka

We are an equal opportunity employer. Apply now!
"""


def _text_pdf(path: Path, text: str, encrypt: StandardEncryption | None = None) -> None:
    c = canvas.Canvas(str(path), pagesize=A4, encrypt=encrypt)
    width, height = A4
    y = height - 50
    for line in text.splitlines():
        if y < 50:
            c.showPage()
            y = height - 50
        is_heading = line.isupper() and line.strip()
        c.setFont("Helvetica-Bold" if is_heading else "Helvetica", 11 if is_heading else 10)
        c.drawString(50, y, line)
        y -= 16 if is_heading else 14
    c.save()


def _two_column_pdf(path: Path, left: str, right: str) -> None:
    c = canvas.Canvas(str(path), pagesize=A4)
    width, height = A4
    c.setFillColorRGB(0.93, 0.95, 0.98)
    c.rect(0, 0, 190, height, fill=1, stroke=0)
    c.setFillColorRGB(0, 0, 0)
    for x, text in ((30, left), (215, right)):
        y = height - 50
        for line in text.splitlines():
            bold = line.isupper() and line.strip()
            c.setFont("Helvetica-Bold" if bold else "Helvetica", 10)
            c.drawString(x, y, line)
            y -= 14
    c.save()


def _scanned_pdf(path: Path, text: str) -> None:
    """Render text to an image and put *only* the image in the PDF - no text layer."""
    img = Image.new("RGB", (1240, 1754), "white")
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 26)
    except OSError:
        font = ImageFont.load_default()
    y = 80
    for line in text.splitlines():
        draw.text((80, y), line, fill=(30, 30, 30), font=font)
        y += 36
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    c = canvas.Canvas(str(path), pagesize=A4)
    c.drawImage(ImageReader(buf), 0, 0, width=A4[0], height=A4[1])
    c.save()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    _text_pdf(OUT / "priya_sharma_backend.pdf", PRIYA)
    _text_pdf(OUT / "rahul_verma_data_analyst.pdf", RAHUL)
    _two_column_pdf(OUT / "sneha_iyer_ml_two_column.pdf", SNEHA_LEFT, SNEHA_RIGHT)
    (OUT / "arjun_mehta_fresher.txt").write_text(ARJUN, encoding="utf-8")
    (OUT / "karthik_rao_no_headings.txt").write_text(NO_HEADINGS, encoding="utf-8")

    # --- edge cases -----------------------------------------------------
    _scanned_pdf(OUT / "edge_scanned_image_only.pdf", PRIYA)
    _text_pdf(OUT / "edge_password_protected.pdf", PRIYA,
              encrypt=StandardEncryption("secret123", canPrint=0))
    _text_pdf(OUT / "edge_blank_page.pdf", " ")
    (OUT / "edge_empty_file.pdf").write_bytes(b"")

    full = (OUT / "priya_sharma_backend.pdf").read_bytes()
    (OUT / "edge_corrupted_truncated.pdf").write_bytes(full[: len(full) // 3])
    # a Word file someone renamed to .pdf
    (OUT / "edge_renamed_not_a_pdf.pdf").write_bytes(b"PK\x03\x04" + b"\x00" * 200)
    (OUT / "edge_jd_uploaded_as_resume.txt").write_text(JD_AS_RESUME, encoding="utf-8")

    for f in sorted(OUT.iterdir()):
        print(f"{f.name:40s} {f.stat().st_size:>8,d} bytes")


if __name__ == "__main__":
    main()
