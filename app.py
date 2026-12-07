"""Resume vs JD matcher - Streamlit front end.

Run:  streamlit run app.py
"""
from __future__ import annotations

import json
import os
from datetime import date
from pathlib import Path

import streamlit as st

import ui
from matcher import extract, llm, questions, sections, skills, summary
from matcher.scoring import CREDITS, STATUS_LABELS, WEIGHTS, analyse

ROOT = Path(__file__).parent
SAMPLE_RESUMES = ROOT / "test_data" / "resumes"
SAMPLE_JDS = ROOT / "test_data" / "jds"

# label -> (resume file, jd file)
SAMPLES = {
    "Solutions engineer vs FDE role": ("vikram_nair_solutions_engineer.pdf", "forward_deployed_engineer.txt"),
    "Senior backend - GCP instead of AWS": ("ananya_kulkarni_senior_backend.pdf", "backend_engineer.txt"),
    "Frontend developer vs frontend role": ("mohammed_faizan_frontend.pdf", "frontend_engineer.txt"),
    "Frontend developer vs backend role": ("mohammed_faizan_frontend.pdf", "backend_engineer.txt"),
    "DevOps engineer vs backend role": ("rohan_kapoor_devops.pdf", "backend_engineer.txt"),
    "Keyword-stuffed resume vs backend role": ("kunal_joshi_keyword_stuffed.pdf", "backend_engineer.txt"),
    "Data analyst - Word (.docx) resume": ("divya_menon_data_analyst.docx", "data_analyst.txt"),
    "Strong match: backend engineer (PDF)": ("priya_sharma_backend.pdf", "backend_engineer.txt"),
    "Two-column ML resume vs FDE role": ("sneha_iyer_ml_two_column.pdf", "forward_deployed_engineer.txt"),
    "Career switch: data analyst vs FDE role": ("rahul_verma_data_analyst.pdf", "forward_deployed_engineer.txt"),
    "Data analyst vs data analyst role": ("rahul_verma_data_analyst.pdf", "data_analyst.txt"),
    "Fresher vs senior role (TXT)": ("arjun_mehta_fresher.txt", "backend_engineer.txt"),
    "Resume with no section headings": ("karthik_rao_no_headings.txt", "backend_engineer.txt"),
    "Edge case: scanned / image-only PDF": ("edge_scanned_image_only.pdf", "backend_engineer.txt"),
    "Edge case: password-protected PDF": ("edge_password_protected.pdf", "backend_engineer.txt"),
    "Edge case: corrupted (truncated) PDF": ("edge_corrupted_truncated.pdf", "backend_engineer.txt"),
    "Edge case: .docx renamed to .pdf": ("edge_renamed_not_a_pdf.pdf", "backend_engineer.txt"),
    "Edge case: empty file (0 bytes)": ("edge_empty_file.pdf", "backend_engineer.txt"),
    "Edge case: blank PDF page": ("edge_blank_page.pdf", "backend_engineer.txt"),
    "Edge case: JD uploaded as the resume": ("edge_jd_uploaded_as_resume.txt", "backend_engineer.txt"),
    "Edge case: vague JD with almost no skills": ("priya_sharma_backend.pdf", "vague_jd.txt"),
}
NO_SAMPLE = "Choose a scenario..."
MIN_JD_CHARS = 80

st.set_page_config(
    page_title="Resume vs JD Matcher | darwinbox",
    page_icon=str(ui.FAVICON),
    layout="wide",
)
st.html(ui.CSS)
st.logo(str(ui.LOGO), size="large")


def _groq_key_from_env() -> str:
    key = os.getenv("GROQ_API_KEY", "")
    if not key:
        try:
            key = st.secrets.get("GROQ_API_KEY", "")
        except Exception:  # no secrets.toml - that's fine
            key = ""
    return key


def _load_sample() -> None:
    choice = st.session_state.sample
    st.session_state.pop("result", None)
    if choice == NO_SAMPLE:
        return
    _, jd_file = SAMPLES[choice]
    st.session_state.jd_text = (SAMPLE_JDS / jd_file).read_text(encoding="utf-8")
    st.session_state.resume_source = "Sample"


# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.subheader("Quick demo")
    st.selectbox(
        "Load a test scenario",
        [NO_SAMPLE, *SAMPLES],
        key="sample",
        on_change=_load_sample,
        help="Self-made resumes and JDs from test_data/, including broken files.",
    )
    st.caption("Fills in the resume and JD with one of the sample pairs.")

    st.divider()
    st.subheader("Settings")
    extra_raw = st.text_input(
        "Extra must-have skills",
        placeholder="e.g. Salesforce, Workday, SAP",
        help="Skills the built-in dictionary doesn't know about. Comma separated. "
        "They are always treated as required.",
    )
    use_llm = st.toggle(
        "Polish questions with an LLM",
        value=False,
        help="Optional. Uses the Groq free tier to rephrase the three rule-based questions. "
        "The scoring never uses an LLM.",
    )
    api_key = ""
    if use_llm:
        api_key = st.text_input("Groq API key", value=_groq_key_from_env(), type="password")
        st.caption("Free key at console.groq.com. Without one the app uses rule-based questions.")

    st.divider()
    with st.expander("How scoring works"):
        st.markdown(
            f"""
- Required skill = **{WEIGHTS['required']:g} pts**, nice-to-have = **{WEIGHTS['preferred']:g} pt**
- Credit: used in Experience/Projects **{CREDITS['demonstrated']:.0%}**, implied by a related
  tool **{CREDITS['inferred']:.0%}**, only in a Skills list **{CREDITS['listed']:.0%}**, missing **0%**
- Score = points earned / points possible
- 75+ strong, 50-74 partial, below 50 weak
"""
        )


# ------------------------------------------------------------------ inputs
st.html(ui.header())

left, right = st.columns(2, gap="large")

with left:
    with st.container(border=True):
        st.html(ui.step(1, "Candidate resume", "Upload a file, paste the text, or use a sample from the sidebar."))
        source = st.radio(
            "Resume source",
            ["Upload file", "Paste text", "Sample"],
            key="resume_source",
            horizontal=True,
            label_visibility="collapsed",
        )
        uploaded, pasted = None, ""
        if source == "Upload file":
            uploaded = st.file_uploader(
                "Resume file",
                type=["pdf", "docx", "txt"],
                help="PDF, DOCX or TXT, up to 5 MB.",
                label_visibility="collapsed",
            )
        elif source == "Paste text":
            pasted = st.text_area(
                "Paste the resume text",
                height=220,
                placeholder="Useful for scanned resumes - copy the text out of the PDF viewer.",
                label_visibility="collapsed",
            )
        else:
            sample = st.session_state.get("sample", NO_SAMPLE)
            if sample == NO_SAMPLE:
                st.info("Pick a test scenario in the sidebar.")
            else:
                st.success(f"Sample resume loaded: **{SAMPLES[sample][0]}**")

with right:
    with st.container(border=True):
        st.html(ui.step(2, "Job description", "Paste the full JD. 'Requirements' and 'Nice to have' headings help."))
        jd_text = st.text_area(
            "Job description",
            key="jd_text",
            height=220,
            placeholder="e.g.\n\nRequirements\n- 3+ years of Python\n- PostgreSQL, Docker, AWS\n\nNice to have\n- Kafka",
            label_visibility="collapsed",
        )

run = st.button("Analyse match", key="analyse", type="primary", width="stretch")


# ------------------------------------------------------------------ analysis
def _read_resume() -> extract.ExtractResult | None:
    if source == "Upload file":
        if uploaded is None:
            return None
        return extract.extract_text(uploaded.name, uploaded.getvalue())
    if source == "Paste text":
        if not pasted.strip():
            return None
        result = extract.ExtractResult(text=extract.clean_text(pasted), source="pasted text")
        if len(result.text) < extract.MIN_USEFUL_CHARS:
            result.warnings.append("The pasted resume is very short - the score may not mean much.")
        return result
    sample = st.session_state.get("sample", NO_SAMPLE)
    if sample == NO_SAMPLE:
        return None
    path = SAMPLE_RESUMES / SAMPLES[sample][0]
    return extract.extract_text(path.name, path.read_bytes())


if run:
    st.session_state.pop("result", None)
    resume = _read_resume()
    problems = []
    if resume is None:
        problems.append("Add a resume first (upload, paste or pick a sample).")
    elif resume.error:
        problems.append(f"**Couldn't read the resume** ({resume.source}): {resume.error}")
    if not jd_text.strip():
        problems.append("Paste a job description.")
    elif len(jd_text.strip()) < MIN_JD_CHARS:
        problems.append(
            f"The JD is only {len(jd_text.strip())} characters. Paste the full description - "
            "a job title alone isn't enough to score against."
        )

    if problems:
        for p in problems:
            st.error(p)
        if resume is not None and resume.error:
            st.caption("Tip: switch the resume source to **Paste text** to work around unreadable files.")
    else:
        extra = skills.normalise_custom(extra_raw)
        report = analyse(resume.text, jd_text, extra)
        drafts = questions.generate(report)
        role = sections.guess_job_title(jd_text)

        q_list, q_note = drafts, "Rule-based"
        if use_llm:
            if not api_key:
                q_note = "Rule-based (LLM toggle is on but no API key was given)"
            else:
                with st.spinner("Asking the LLM to polish the questions..."):
                    try:
                        q_list = llm.polish_questions(drafts, role, resume.text, api_key)
                        q_note = "LLM-polished, validated against the rule-based targets"
                    except llm.LLMError as exc:
                        q_note = f"Rule-based (LLM output rejected: {exc})"

        st.session_state.result = {
            "resume": resume,
            "report": report,
            "questions": q_list,
            "questions_note": q_note,
            "warnings": resume.warnings + sections.resume_sanity_warnings(resume.text),
        }
        # editable in the Summary tab; kept in session state so the header follows edits
        st.session_state.candidate_name = sections.guess_candidate_name(resume.text)
        st.session_state.role_name = role


# ------------------------------------------------------------------ results
def _score_table(report) -> list[dict]:
    return [
        {
            "Skill": r.skill,
            "Category": r.category,
            "JD importance": "Required" if r.importance == "required" else "Nice-to-have",
            "Resume status": STATUS_LABELS[r.status],
            "Weight": r.weight,
            "Credit": r.credit,
            "Points": round(r.points, 2),
            "Evidence": r.evidence or ("Related: " + ", ".join(r.adjacent) if r.adjacent else ""),
        }
        for r in report.results
    ]


result = st.session_state.get("result")
if not result:
    st.html(ui.empty_state())
else:
    report = result["report"]
    candidate = st.session_state.get("candidate_name") or "Candidate"
    role = st.session_state.get("role_name") or "this role"

    st.write("")
    for w in result["warnings"]:
        st.warning(w)
    for n in report.notes:
        st.info(n)

    st.html(ui.score_hero(report, candidate, role, summary.recommendation(report)))
    st.html(ui.kpi_row(report))
    st.write("")

    tab_skills, tab_q, tab_sum, tab_how, tab_raw = st.tabs(
        ["Skill breakdown", "Screening questions", "Summary & export", "How this was scored", "What the parser read"]
    )

    with tab_skills:
        st.html(ui.legend())
        col_m, col_g = st.columns(2, gap="medium")
        with col_m:
            st.html(ui.skill_list("Matched skills", report.matched, "None of the JD's skills were found."))
        with col_g:
            st.html(ui.skill_list("Missing / gap skills", report.missing, "No gaps against the JD's skills."))

    with tab_q:
        st.caption(f"Source: {result['questions_note']}")
        st.html(ui.question_cards(result["questions"]))

    summary_text = summary.build(report, candidate, role)
    with tab_sum:
        n1, n2 = st.columns(2)
        n1.text_input("Candidate name", key="candidate_name")
        n2.text_input("Role", key="role_name")
        st.caption("5-line summary - use the copy icon on the right, or download it.")
        st.code(summary_text, language=None, wrap_lines=True)
        slug = "".join(ch if ch.isalnum() else "_" for ch in candidate.lower()).strip("_") or "candidate"
        full_report = {
            "candidate": candidate,
            "role": role,
            "generated_on": date.today().isoformat(),
            "score": None if report.low_confidence else report.score,
            "label": report.label,
            "points": {"earned": report.earned, "possible": report.possible},
            "skills": _score_table(report),
            "experience": {
                "required_years": report.required_years,
                "candidate_years": report.candidate_years,
                "date_ranges_found": report.date_ranges,
            },
            "screening_questions": [{"question": q.text, "why": q.reason} for q in result["questions"]],
            "summary": summary_text.splitlines(),
            "notes": report.notes + result["warnings"],
        }
        d1, d2 = st.columns(2)
        d1.download_button(
            "Download summary (.txt)",
            summary_text + "\n",
            file_name=f"{slug}_summary.txt",
            mime="text/plain",
            width="stretch",
        )
        d2.download_button(
            "Download full report (.json)",
            json.dumps(full_report, indent=2),
            file_name=f"{slug}_report.json",
            mime="application/json",
            width="stretch",
        )

    with tab_how:
        if report.results:
            st.html(ui.formula(report))
            st.write("")
            st.dataframe(
                _score_table(report),
                width="stretch",
                hide_index=True,
                column_config={
                    "Weight": st.column_config.NumberColumn(format="%.0f", width="small"),
                    "Credit": st.column_config.NumberColumn(format="%.1f", width="small"),
                    "Points": st.column_config.NumberColumn(format="%.1f", width="small"),
                    "Evidence": st.column_config.TextColumn(width="large"),
                },
            )
        else:
            st.info("No recognised skills in the JD, so there is nothing to score.")
        if report.date_ranges:
            st.caption("Date ranges used for experience: " + "; ".join(report.date_ranges))

    with tab_raw:
        res = result["resume"]
        meta = f"Source: {res.source}"
        if res.pages:
            meta += f" · {res.pages} page(s)"
        st.caption(meta + f" · {len(res.text):,} characters")
        found = [s for s in report.resume_sections if s != "header"]
        st.markdown("Sections detected: " + (", ".join(f"`{s}`" for s in found) or "_none_"))
        st.text_area("Extracted text", res.text, height=350, disabled=True)

st.html(ui.footer())
