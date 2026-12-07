from datetime import date
from pathlib import Path

from matcher import experience, questions, sections, summary
from matcher.extract import extract_text
from matcher.scoring import analyse

DATA = Path(__file__).parent.parent / "test_data"

JD = """Backend Engineer

Requirements:
- 3+ years of experience
- Python and PostgreSQL
- Docker

Nice to have:
- Kafka
"""

RESUME = """Test Person
test@example.com

EXPERIENCE
Engineer, Acme  Jan 2020 - Jan 2023
- Built APIs in Django backed by PostgreSQL, cutting response time by 40%

SKILLS
Python, Docker
"""


def _resume(name):
    path = DATA / "resumes" / name
    return extract_text(path.name, path.read_bytes()).text


def _jd(name):
    return (DATA / "jds" / name).read_text(encoding="utf-8")


def test_score_is_computed_from_the_table():
    report = analyse(RESUME, JD)
    by_skill = {r.skill: r for r in report.results}

    assert by_skill["PostgreSQL"].status == "demonstrated"
    # named in skills and implied by Django -> counts as used
    assert by_skill["Python"].status == "demonstrated"
    assert by_skill["Docker"].status == "listed"
    assert by_skill["Kafka"].status == "missing"
    assert by_skill["Kafka"].importance == "preferred"

    # 2*1 + 2*1 + 2*0.6 + 1*0 = 5.2 of 7
    assert report.possible == 7
    assert report.earned == 5.2
    assert report.score == round(100 * 5.2 / 7)


def test_inline_nice_to_have_is_downgraded():
    jd = "Requirements:\n- Python\n- Kafka experience is a plus\n- Docker\n- SQL"
    report = analyse(RESUME, jd)
    kafka = next(r for r in report.results if r.skill == "Kafka")
    assert kafka.importance == "preferred"


def test_benefits_section_is_ignored():
    jd = JD + "\nWhat We Offer\n- Free Kubernetes training budget\n"
    report = analyse(RESUME, jd)
    assert "Kubernetes" not in {r.skill for r in report.results}


def test_vague_jd_is_low_confidence_not_a_zero():
    report = analyse(_resume("priya_sharma_backend.pdf"), _jd("vague_jd.txt"))
    assert report.low_confidence
    assert "not scored" in summary.build(report, "Priya", "Dev").splitlines()[0]


def test_same_input_same_score():
    a = analyse(RESUME, JD)
    b = analyse(RESUME, JD)
    assert a.score == b.score and a.earned == b.earned


def test_sample_scores_are_ordered_sensibly():
    jd = _jd("backend_engineer.txt")
    strong = analyse(_resume("priya_sharma_backend.pdf"), jd).score
    mid = analyse(_resume("karthik_rao_no_headings.txt"), jd).score
    weak = analyse(_resume("arjun_mehta_fresher.txt"), jd).score
    assert strong >= 75
    assert strong > mid > weak


def test_education_dates_dont_count_as_experience():
    report = analyse(_resume("arjun_mehta_fresher.txt"), _jd("backend_engineer.txt"))
    assert report.candidate_years is not None and report.candidate_years < 1


def test_experience_parsing():
    assert experience.required_years("Need 5+ years of experience in Python") == 5
    assert experience.required_years("3-5 yrs exp. required") == 3
    assert experience.required_years("Minimum experience: 4 years") == 4
    assert experience.required_years("We were founded 10 years ago") is None

    years, _ = experience.resume_years(
        "Jan 2020 - Dec 2021\nJun 2021 - Present", today=date(2024, 1, 1)
    )
    assert years == 4.0  # overlap merged, not 1.9 + 2.6


def test_summary_is_exactly_five_lines():
    report = analyse(RESUME, JD)
    text = summary.build(report, "Test Person", "Backend Engineer")
    assert len(text.splitlines()) == 5


def test_three_questions_target_gaps_and_claims():
    report = analyse(RESUME, JD)
    qs = questions.generate(report)
    assert len(qs) == 3
    targets = [q.target for q in qs]
    assert "claim" in targets
    assert "Kafka" in targets or "Docker" in targets


def test_swapped_inputs_are_flagged():
    warnings = sections.resume_sanity_warnings(_resume("edge_jd_uploaded_as_resume.txt"))
    assert any("swapped" in w for w in warnings)


def test_real_resume_has_no_sanity_warnings():
    assert sections.resume_sanity_warnings(_resume("priya_sharma_backend.pdf")) == []


def test_name_and_title_guesses():
    assert sections.guess_candidate_name(_resume("karthik_rao_no_headings.txt")) == "Karthik Rao"
    assert sections.guess_job_title(_jd("data_analyst.txt")) == "Data Analyst - Growth"
