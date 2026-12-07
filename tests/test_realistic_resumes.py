"""Checks against the formatted, realistic resumes (scripts/make_realistic_resumes.py)."""
from pathlib import Path

import pytest

from matcher import questions, summary
from matcher.extract import extract_text
from matcher.scoring import analyse

DATA = Path(__file__).parent.parent / "test_data"


def _resume(name):
    path = DATA / "resumes" / name
    result = extract_text(path.name, path.read_bytes())
    assert result.ok, result.error
    return result.text


def _jd(name):
    return (DATA / "jds" / name).read_text(encoding="utf-8")


def _report(resume, jd):
    return analyse(_resume(resume), _jd(jd))


@pytest.mark.parametrize("resume", [
    "vikram_nair_solutions_engineer.pdf",
    "ananya_kulkarni_senior_backend.pdf",
    "mohammed_faizan_frontend.pdf",
    "rohan_kapoor_devops.pdf",
    "kunal_joshi_keyword_stuffed.pdf",
])
def test_bullet_glyphs_are_cleaned(resume):
    # reportlab bullets come out of pdfminer as "(cid:127)" - same as many real PDFs
    assert "(cid:" not in _resume(resume)


def test_each_resume_scores_best_against_its_own_role():
    assert _report("vikram_nair_solutions_engineer.pdf", "forward_deployed_engineer.txt").score >= 85
    assert _report("mohammed_faizan_frontend.pdf", "frontend_engineer.txt").score >= 85
    assert _report("divya_menon_data_analyst.docx", "data_analyst.txt").score >= 85
    assert _report("mohammed_faizan_frontend.pdf", "backend_engineer.txt").score < 30


def test_gcp_candidate_gets_aws_as_gap_with_related_skill():
    report = _report("ananya_kulkarni_senior_backend.pdf", "backend_engineer.txt")
    aws = next(r for r in report.results if r.skill == "AWS")
    assert aws.status == "missing" and aws.adjacent == ["GCP"]
    assert any("GCP" in q.text and "AWS" in q.text for q in questions.generate(report))


def test_keyword_stuffing_is_called_out():
    report = _report("kunal_joshi_keyword_stuffed.pdf", "backend_engineer.txt")
    assert report.mostly_listed
    assert report.score < 75  # lists every required skill, but none are backed by work
    assert report.experience_gap and report.experience_gap >= 2
    assert summary.recommendation(report).startswith("Verify")


def test_docx_skills_table_stays_in_skills_section():
    report = _report("divya_menon_data_analyst.docx", "data_analyst.txt")
    assert "Power BI" in report.resume_sections["skills"]
    assert "Power BI" not in report.resume_sections.get("certifications", "")
    power_bi = next(r for r in report.results if r.skill == "Power BI")
    assert power_bi.status == "listed"  # only ever used Tableau / Looker at work


def test_no_question_about_trivial_listed_skills():
    report = _report("mohammed_faizan_frontend.pdf", "frontend_engineer.txt")
    assert not any(q.target == "Git" for q in questions.generate(report))


def test_improvement_claim_keeps_its_numbers():
    report = _report("vikram_nair_solutions_engineer.pdf", "forward_deployed_engineer.txt")
    claims = questions.find_claims(report)
    assert any("3 days to 4 hours" in c for c in claims)
