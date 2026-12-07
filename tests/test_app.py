"""Drive the Streamlit app headlessly through every sample scenario."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parent.parent / "app.py")

# labels must match app.SAMPLES
GOOD = [
    "Solutions engineer vs FDE role",
    "Senior backend - GCP instead of AWS",
    "Frontend developer vs frontend role",
    "Frontend developer vs backend role",
    "DevOps engineer vs backend role",
    "Keyword-stuffed resume vs backend role",
    "Data analyst - Word (.docx) resume",
    "Strong match: backend engineer (PDF)",
    "Two-column ML resume vs FDE role",
    "Career switch: data analyst vs FDE role",
    "Data analyst vs data analyst role",
    "Fresher vs senior role (TXT)",
    "Resume with no section headings",
    "Edge case: JD uploaded as the resume",
    "Edge case: vague JD with almost no skills",
]

BROKEN = [
    "Edge case: scanned / image-only PDF",
    "Edge case: password-protected PDF",
    "Edge case: corrupted (truncated) PDF",
    "Edge case: .docx renamed to .pdf",
    "Edge case: empty file (0 bytes)",
    "Edge case: blank PDF page",
]


def _run_sample(label):
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.selectbox(key="sample").set_value(label).run()
    at.button(key="analyse").click().run()
    assert not at.exception, at.exception
    return at


@pytest.mark.parametrize("label", GOOD)
def test_good_samples_render_results(label):
    at = _run_sample(label)
    assert not at.error
    assert len(at.tabs) == 5
    summary_block = at.code[0].value
    assert len(summary_block.splitlines()) == 5


@pytest.mark.parametrize("label", BROKEN)
def test_broken_files_show_an_error_not_a_crash(label):
    at = _run_sample(label)
    assert at.error
    assert "Couldn't read the resume" in at.error[0].value


def test_missing_inputs():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.button(key="analyse").click().run()
    messages = " ".join(e.value for e in at.error)
    assert "Add a resume" in messages
    assert "Paste a job description" in messages


def test_pasted_resume_with_short_jd():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.radio(key="resume_source").set_value("Paste text").run()
    at.text_area[0].input("Jane Doe\nEXPERIENCE\nBuilt Python services on AWS for 3 years.").run()
    at.text_area(key="jd_text").input("Python dev").run()
    at.button(key="analyse").click().run()
    assert any("only 10 characters" in e.value for e in at.error)
