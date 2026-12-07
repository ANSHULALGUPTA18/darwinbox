"""Generate realistic, properly formatted resumes in test_data/resumes/.

These look like what a recruiter actually receives: name header, contact line,
section rules, bold job titles with right-aligned dates, wrapped bullet points,
multi-page PDFs and a Word file with a skills table. Every person, company and
contact detail here is fictional.

Run from the project root:  python scripts/make_realistic_resumes.py
"""
from __future__ import annotations

from pathlib import Path

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT = Path(__file__).resolve().parent.parent / "test_data" / "resumes"

ACCENT = colors.HexColor("#1f4e79")
GREY = colors.HexColor("#555555")

NAME = ParagraphStyle("name", fontName="Helvetica-Bold", fontSize=20, leading=24)
HEADLINE = ParagraphStyle("headline", fontName="Helvetica", fontSize=11, leading=14, textColor=ACCENT)
CONTACT = ParagraphStyle("contact", fontName="Helvetica", fontSize=9, leading=12, textColor=GREY)
SECTION = ParagraphStyle("section", fontName="Helvetica-Bold", fontSize=11, leading=14,
                         textColor=ACCENT, spaceBefore=10)
BODY = ParagraphStyle("body", fontName="Helvetica", fontSize=9.5, leading=12.5)
ROLE = ParagraphStyle("role", fontName="Helvetica", fontSize=10, leading=13)
DATES = ParagraphStyle("dates", parent=ROLE, alignment=TA_RIGHT, textColor=GREY)
BULLET = ParagraphStyle("bullet", parent=BODY, leftIndent=12, bulletIndent=2, spaceAfter=1.5)


# ----------------------------------------------------------------------------
# Resume content. Each is (header, sections) where a section is either a list
# of jobs, a list of bullet strings, or a list of (label, value) skill rows.
# ----------------------------------------------------------------------------

VIKRAM = {
    "file": "vikram_nair_solutions_engineer.pdf",
    "name": "Vikram Nair",
    "headline": "Solutions Engineer  |  Integrations, Python, Applied LLMs",
    "contact": "vikram.nair.dev@example.com  |  +91 98201 44782  |  Mumbai, India  |  github.com/vikram-nair-dev",
    "summary": (
        "Solutions engineer with 4 years of experience connecting a B2B SaaS platform to enterprise "
        "customers' HR, payroll and identity systems. Equally comfortable on a discovery call with an "
        "HR head and in the codebase fixing the integration that came out of it."
    ),
    "experience": [
        ("Solutions Engineer", "Helixa Software, Mumbai", "Apr 2024 - Present", [
            "Led technical onboarding for 18 enterprise customers, running discovery calls with HR and IT "
            "teams and turning their requirements into integration specs",
            "Built Python connectors that sync employee data from customer HRMS and payroll systems over "
            "REST APIs and webhooks, handling around 250k records a day",
            "Implemented SAML and OAuth 2.0 SSO for 11 customers and wrote the runbook the rest of the team now follows",
            "Built an internal LLM tool using the OpenAI API and prompt engineering that drafts field-mapping "
            "configs from customer CSV headers, cutting setup time from 3 days to 4 hours",
            "Packaged integration jobs in Docker and deployed them on AWS (ECS, S3, Lambda)",
            "Wrote SQL against PostgreSQL to trace data mismatches during customer migrations",
        ]),
        ("Associate Software Engineer", "Brightpath Tech, Pune", "Jul 2022 - Mar 2024", [
            "Developed Flask services for an appointment booking product used by 300+ clinics",
            "Wrote pytest suites and GitHub Actions workflows, which roughly halved the regressions reaching production",
            "Built a Streamlit dashboard so the support team could look up and retry failed sync jobs themselves",
        ]),
    ],
    "projects": [
        "<b>DocQuery</b> - RAG chatbot over company policy PDFs using LangChain, FAISS and Llama 3. "
        "Built in 36 hours for an internal hackathon (2nd place out of 41 teams).",
    ],
    "skills": [
        ("Languages", "Python, SQL, JavaScript, Bash"),
        ("Backend", "Flask, FastAPI, REST APIs, webhooks, OAuth 2.0, SAML"),
        ("Data", "PostgreSQL, MySQL, Redis"),
        ("Cloud & tooling", "AWS, Docker, GitHub Actions, Git, Postman"),
        ("AI", "LLMs, prompt engineering, RAG, LangChain"),
    ],
    "education": [("B.E. Information Technology", "University of Mumbai", "2018 - 2022")],
    "certifications": ["AWS Certified Developer - Associate (2024)"],
}

ANANYA = {
    "file": "ananya_kulkarni_senior_backend.pdf",
    "name": "Ananya Kulkarni",
    "headline": "Senior Backend Engineer  |  Distributed systems, Go & Python",
    "contact": "ananya.kulkarni@example.com  |  +91 99161 30927  |  Bengaluru  |  linkedin.com/in/ananya-k-backend",
    "summary": (
        "Backend engineer with 8 years of experience building high-throughput logistics and payments "
        "systems. I like owning a system end to end, from the design doc to the 2 a.m. page."
    ),
    "experience": [
        ("Senior Software Engineer", "Kestrel Logistics, Bengaluru", "Jan 2023 - Present", [
            "Own the shipment-tracking platform: 9 Go and Python services processing 40M events a day",
            "Designed an event pipeline on Kafka that replaced nightly batch jobs, so tracking updates reach "
            "customers in under 30 seconds instead of the next morning",
            "Moved all services from VMs to Kubernetes on GCP (GKE), with infrastructure managed in Terraform "
            "and reviewed like any other code",
            "Led the PostgreSQL 11 to 15 upgrade with zero downtime using logical replication",
            "Interviewed 40+ candidates and mentored 4 engineers, two of whom were promoted",
        ]),
        ("Software Engineer II", "Quillpay, Bengaluru", "Jun 2020 - Dec 2022", [
            "Built payment reconciliation APIs in FastAPI backed by PostgreSQL, matching 1.5M transactions a day",
            "Added Redis-based rate limiting that ended a recurring partner API abuse problem",
            "Introduced gRPC between internal services, reducing payload sizes by 60%",
            "Set up Prometheus and Grafana dashboards along with the team's first on-call rotation",
        ]),
        ("Software Engineer", "Nimbletrail Systems, Hyderabad", "Jul 2018 - May 2020", [
            "Wrote Django REST APIs for a fleet management product used by 120 transport companies",
            "Added unit tests with pytest and set up Jenkins CI for the backend repositories",
        ]),
    ],
    "projects": [
        "<b>pgshift</b> (open source) - small Go CLI that checks PostgreSQL schemas for changes that would "
        "lock large tables during migrations. 300+ GitHub stars.",
    ],
    "skills": [
        ("Languages", "Go, Python, SQL"),
        ("Frameworks", "FastAPI, Django, gRPC"),
        ("Data & messaging", "PostgreSQL, Redis, Kafka"),
        ("Infrastructure", "GCP, Kubernetes, Docker, Terraform, Jenkins, Prometheus, Grafana"),
    ],
    "education": [("B.Tech Computer Science and Engineering", "NIT Warangal", "2014 - 2018")],
    "certifications": ["Google Cloud Professional Cloud Architect (2023)"],
}

FAIZAN = {
    "file": "mohammed_faizan_frontend.pdf",
    "name": "Mohammed Faizan",
    "headline": "Frontend Engineer  |  React, TypeScript, Design Systems",
    "contact": "faizan.codes@example.com  |  +91 90002 61835  |  Hyderabad  |  faizan-portfolio.example.com",
    "summary": (
        "Frontend engineer with 5 years of experience building fast, accessible React applications. "
        "I work closely with designers and care about the details users actually notice."
    ),
    "experience": [
        ("Frontend Engineer", "Pixelmint Studio, Hyderabad", "Mar 2023 - Present", [
            "Rebuilt the customer dashboard in React and TypeScript on Next.js; Lighthouse performance score "
            "went from 54 to 92",
            "Built a shared component library of 40+ components with Tailwind CSS and Storybook, now used by 3 product teams",
            "Moved complex form state to Redux Toolkit and wrote Jest and React Testing Library tests, taking coverage to 80%",
            "Worked with the backend team to integrate REST and GraphQL endpoints for the reporting module",
        ]),
        ("Junior Web Developer", "Cloudnest Digital, Hyderabad", "Aug 2021 - Feb 2023", [
            "Built responsive marketing sites in HTML, CSS and JavaScript for 20+ clients",
            "Wrote small Node.js and Express APIs for contact forms and CMS webhooks",
        ]),
    ],
    "projects": [
        "<b>ExpenseMate</b> - personal finance PWA built with Next.js and Firebase, 2,000+ monthly active users",
    ],
    "skills": [
        ("Languages", "JavaScript, TypeScript, HTML, CSS"),
        ("Frameworks", "React, Next.js, Redux, Tailwind CSS"),
        ("Testing & tools", "Jest, React Testing Library, Storybook, Git, Figma"),
    ],
    "education": [("B.Sc Computer Science", "Osmania University, Hyderabad", "2018 - 2021")],
    "certifications": [],
}

ROHAN = {
    "file": "rohan_kapoor_devops.pdf",
    "name": "Rohan Kapoor",
    "headline": "DevOps / Platform Engineer  |  AWS, Kubernetes, Terraform",
    "contact": "rohan.kapoor.ops@example.com  |  +91 98733 50214  |  Noida  |  github.com/rohan-k-ops",
    "summary": (
        "Platform engineer with 6 years of experience running production infrastructure on AWS. "
        "Most of my work is making deploys boring and cloud bills smaller."
    ),
    "experience": [
        ("DevOps Engineer", "Arcwave Media, Noida", "May 2022 - Present", [
            "Run 60+ services on AWS (EKS, RDS, S3) across three environments, with all infrastructure in Terraform",
            "Cut the monthly AWS bill by 28% through rightsizing, spot instances and S3 lifecycle rules",
            "Migrated CI from Jenkins to GitHub Actions; average pipeline time dropped from 25 to 9 minutes",
            "Set up Prometheus, Grafana and PagerDuty alerting, bringing mean time to recovery from 2 hours to 35 minutes",
        ]),
        ("Systems Engineer", "Tetragrid Infotech, Gurugram", "Jul 2020 - Apr 2022", [
            "Automated provisioning of 200+ Linux hosts with Ansible and Bash",
            "Containerised four legacy Java applications with Docker ahead of the move to Kubernetes",
            "Wrote Python scripts to rotate credentials and clean up unused cloud resources every night",
        ]),
    ],
    "projects": [],
    "skills": [
        ("Cloud", "AWS, Terraform, CloudFormation"),
        ("Containers", "Kubernetes, Docker, Helm"),
        ("CI/CD", "Jenkins, GitHub Actions"),
        ("Observability", "Prometheus, Grafana"),
        ("Scripting", "Python, Bash, Linux"),
    ],
    "education": [("B.Tech Electronics and Communication", "GGSIP University, Delhi", "2016 - 2020")],
    "certifications": ["Certified Kubernetes Administrator (CKA)", "AWS Solutions Architect - Associate"],
}

KUNAL = {
    "file": "kunal_joshi_keyword_stuffed.pdf",
    "name": "Kunal Joshi",
    "headline": "Full Stack Developer",
    "contact": "kunal.joshi.fs@example.com  |  +91 97650 18823  |  Pune",
    "summary": (
        "Passionate and hardworking full stack developer skilled in Python, Java, Go, React, Angular, "
        "Node.js, Django, FastAPI, Kubernetes, Docker, AWS, Azure, GCP, Kafka, Redis, PostgreSQL, MongoDB, "
        "Terraform, GraphQL and Machine Learning. Looking for a challenging role in a reputed organisation."
    ),
    "experience": [
        ("Technical Support Engineer", "Supportly Services, Pune", "Jun 2025 - Present", [
            "Resolve 40+ customer tickets a day for a SaaS accounting product",
            "Run basic SQL queries to look up customer records for the billing team",
            "Escalate bugs to the engineering team with clear reproduction steps",
        ]),
    ],
    "projects": [
        "<b>To-Do App</b> - simple task list built with HTML, CSS and JavaScript",
    ],
    "skills": [
        ("Languages", "Python, Java, Go, JavaScript, TypeScript, C++, SQL"),
        ("Frameworks", "Django, FastAPI, Flask, Spring Boot, React, Angular, Node.js"),
        ("Cloud & DevOps", "AWS, Azure, GCP, Docker, Kubernetes, Terraform, Jenkins, CI/CD"),
        ("Data", "PostgreSQL, MySQL, MongoDB, Redis, Kafka, Elasticsearch"),
        ("Other", "GraphQL, Machine Learning, Microservices, System Design, pytest"),
    ],
    "education": [("B.Sc Information Technology", "Savitribai Phule Pune University", "2021 - 2024")],
    "certifications": [],
}

PDF_RESUMES = [VIKRAM, ANANYA, FAIZAN, ROHAN, KUNAL]


def _section(title: str) -> list:
    return [
        Paragraph(title.upper(), SECTION),
        HRFlowable(width="100%", thickness=0.6, color=ACCENT, spaceBefore=1, spaceAfter=4),
    ]


def _row(left: str, right: str, width: float) -> Table:
    t = Table([[Paragraph(left, ROLE), Paragraph(right, DATES)]], colWidths=[width * 0.72, width * 0.28])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
    ]))
    return t


def build_pdf(r: dict) -> Path:
    path = OUT / r["file"]
    doc = SimpleDocTemplate(
        str(path), pagesize=A4,
        leftMargin=1.7 * cm, rightMargin=1.7 * cm, topMargin=1.5 * cm, bottomMargin=1.5 * cm,
        title=f"{r['name']} - Resume", author=r["name"],
    )
    width = doc.width
    story = [
        Paragraph(r["name"], NAME),
        Paragraph(r["headline"], HEADLINE),
        Spacer(1, 2),
        Paragraph(r["contact"], CONTACT),
        Spacer(1, 4),
    ]

    story += _section("Summary")
    story.append(Paragraph(r["summary"], BODY))

    story += _section("Experience")
    for title, company, dates, bullets in r["experience"]:
        story.append(_row(f"<b>{title}</b>, {company}", dates, width))
        for b in bullets:
            story.append(Paragraph(b, BULLET, bulletText="•"))

    if r["projects"]:
        story += _section("Projects")
        for p in r["projects"]:
            story.append(Paragraph(p, BULLET, bulletText="•"))

    story += _section("Skills")
    for label, value in r["skills"]:
        story.append(Paragraph(f"<b>{label}:</b> {value}", BODY))

    story += _section("Education")
    for degree, school, years in r["education"]:
        story.append(_row(f"<b>{degree}</b>, {school}", years, width))

    if r["certifications"]:
        story += _section("Certifications")
        for c in r["certifications"]:
            story.append(Paragraph(c, BULLET, bulletText="•"))

    doc.build(story)
    return path


# ----------------------------------------------------------------------------
# DOCX: the format a lot of Indian job portals still hand recruiters.
# Skills sit in a table in the middle of the document on purpose.
# ----------------------------------------------------------------------------

def build_divya_docx() -> Path:
    path = OUT / "divya_menon_data_analyst.docx"
    d = docx.Document()
    style = d.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10.5)

    def heading(text):
        p = d.add_paragraph()
        run = p.add_run(text.upper())
        run.bold = True
        run.font.size = Pt(11.5)
        run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(2)

    def job(title, company, dates):
        p = d.add_paragraph()
        p.add_run(title).bold = True
        p.add_run(f", {company}")
        p.add_run(f"\t{dates}").italic = True
        p.paragraph_format.tab_stops.add_tab_stop(docx.shared.Cm(17), alignment=2)  # right tab
        p.paragraph_format.space_after = Pt(0)

    def bullet(text):
        d.add_paragraph(text, style="List Bullet")

    name = d.add_paragraph()
    r = name.add_run("Divya Menon")
    r.bold = True
    r.font.size = Pt(20)
    d.add_paragraph("Senior Data Analyst  |  Product & Growth Analytics")
    contact = d.add_paragraph("divya.menon.analytics@example.com  |  +91 94470 22615  |  Bengaluru")
    contact.alignment = WD_ALIGN_PARAGRAPH.LEFT

    heading("Summary")
    d.add_paragraph(
        "Data analyst with 5 years of experience in e-commerce and FMCG. I build the dashboards and "
        "experiments that product and marketing teams use to decide what to do next."
    )

    heading("Experience")
    job("Senior Data Analyst", "Trellis Commerce, Bengaluru", "Feb 2024 - Present")
    bullet("Own the growth analytics stack: dbt models on BigQuery feeding 25 Looker dashboards")
    bullet("Designed and analysed 30+ A/B tests on checkout; one pricing test lifted conversion by 4.2%")
    bullet("Built a churn early-warning model in Python (Pandas, scikit-learn) that the retention team reviews every week")
    bullet("Scheduled the daily data refresh with Airflow and added data quality checks that catch broken loads before 9 a.m.")
    job("Data Analyst", "Medley Foods, Kochi", "Jun 2021 - Jan 2024")
    bullet("Wrote SQL for weekly sales reporting and automated 6 manual Excel reports, saving about 10 hours a week")
    bullet("Built Tableau dashboards for 14 regional sales managers")
    bullet("Presented monthly insights to the leadership team")

    heading("Skills")
    table = d.add_table(rows=0, cols=2)
    table.style = "Light Grid Accent 1"
    for label, value in [
        ("SQL & warehouses", "SQL, BigQuery, Snowflake"),
        ("Visualisation", "Tableau, Looker, Power BI"),
        ("Python", "Pandas, NumPy, scikit-learn"),
        ("Other", "Excel, dbt, Airflow, Statistics"),
    ]:
        row = table.add_row().cells
        row[0].text = label
        row[1].text = value

    heading("Education")
    job("M.Sc Statistics", "University of Kerala", "2019 - 2021")
    job("B.Sc Mathematics", "St. Teresa's College, Kochi", "2016 - 2019")

    heading("Certifications")
    bullet("Google Data Analytics Professional Certificate")

    d.save(path)
    return path


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    made = [build_pdf(r) for r in PDF_RESUMES]
    made.append(build_divya_docx())
    for p in made:
        print(f"{p.name:42s} {p.stat().st_size:>8,d} bytes")


if __name__ == "__main__":
    main()
