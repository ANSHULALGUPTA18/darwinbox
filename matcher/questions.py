"""Three screening questions, aimed at the gaps and at claims worth checking.

Rule-based by default. If an LLM key is configured the app can ask the model to
rephrase/sharpen them (see llm.py), but the *targets* always come from here, so
the model can't invent a gap the scorer didn't find.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .scoring import MatchReport
from .sections import EVIDENCE_SECTIONS
from .skills import find_skill

_ACTION_VERBS = re.compile(
    r"\b(built|designed|led|launched|reduced|increased|improved|cut|scaled|migrated|"
    r"automated|optimi[sz]ed|architected|owned|delivered|saved|grew|drove|implemented|deployed)\b",
    re.IGNORECASE,
)
# claims of *improvement* (vs. claims of scale like "20+ clients") - these get the
# "how was it measured, what was the baseline" question
_IMPROVEMENT = re.compile(
    r"\d+(?:\.\d+)?\s*%|\d+(?:\.\d+)?x\b|\bfrom\b.{1,40}?\bto\b|\b(?:reduc|cut|increas|improv|lift|sav|"
    r"drop|halv|boost|grew|doubl)\w*",
    re.IGNORECASE,
)
# Skills everyone lists and nobody needs screening on. Still scored, but never
# worth one of the three questions.
_LOW_SIGNAL = {"Git", "HTML", "CSS", "Excel", "Jira", "Postman", "Linux", "Agile", "REST APIs"}

_METRIC = re.compile(r"\d+(?:\.\d+)?\s*(?:%|x\b|k\b|m\b|ms\b|hrs?\b|hours|users|customers|clients|crore|lakh|\+)", re.IGNORECASE)


@dataclass
class Question:
    text: str
    reason: str
    target: str  # skill name, "claim" or "experience"


def _bullets(body: str) -> list[str]:
    """Re-join bullets that the PDF wrapped onto several lines."""
    out: list[str] = []
    for line in body.splitlines():
        line = line.strip()
        if not line:
            continue
        if out and line[0].islower() and not out[-1].endswith("."):
            out[-1] += " " + line
        else:
            out.append(line)
    return out


def find_claims(report: MatchReport, limit: int = 5) -> list[str]:
    """Resume lines that make a concrete, checkable claim."""
    matched = [r.skill for r in report.matched]
    candidates = []
    for name, body in report.resume_sections.items():
        if name not in EVIDENCE_SECTIONS:
            continue
        for line in _bullets(body):
            line = line.strip(" -*")
            if len(line) < 30:
                continue
            score = 0
            if _METRIC.search(line):
                score += 2
            if _IMPROVEMENT.search(line):
                score += 1
            if _ACTION_VERBS.search(line):
                score += 1
            if any(find_skill(s, line) for s in matched):
                score += 1
            if score >= 2:
                candidates.append((score, line))
    candidates.sort(key=lambda c: -c[0])
    out = []
    for _, line in candidates[:limit]:
        out.append(line if len(line) <= 240 else line[:237].rsplit(" ", 1)[0] + "...")
    return out


_MISSING_BY_CATEGORY = {
    "Cloud & DevOps": (
        "The role involves {skill}, and I couldn't find it on your resume. How do you deploy "
        "and run services today, and how quickly do you think you could get hands-on with {skill}?"
    ),
    "Databases": (
        "{skill} is part of our stack but isn't on your resume. Which datastores have you designed "
        "schemas or tuned queries for, and what would be new for you in {skill}?"
    ),
    "Data & ML": (
        "We rely on {skill} and it doesn't appear on your resume. What's the closest work you've "
        "done to it, and what would you need to learn first to be productive?"
    ),
}
_MISSING_DEFAULT = (
    "{skill} is {need} for this role and doesn't appear on your resume. Have you used it "
    "anywhere - even in a side project? If not, how would you ramp up in your first few weeks?"
)


def _missing_question(result) -> Question:
    if result.adjacent:
        adj = result.adjacent[0]
        text = (
            f"The role needs {result.skill}; your resume shows {adj} instead. What carries over "
            f"from {adj} to {result.skill}, and what do you expect to be genuinely new?"
        )
        reason = f"Missing {result.importance} skill: {result.skill} (has adjacent {adj})"
    else:
        template = _MISSING_BY_CATEGORY.get(result.category, _MISSING_DEFAULT)
        need = "a requirement" if result.importance == "required" else "a nice-to-have"
        text = template.format(skill=result.skill, need=need)
        reason = f"Missing {result.importance} skill: {result.skill}"
    return Question(text, reason, result.skill)


def _listed_question(result) -> Question:
    return Question(
        f"You list {result.skill} under skills, but it doesn't come up in any of your roles or "
        f"projects. When did you last use it for real, and what did you build with it?",
        f"{result.skill} is listed but not backed by any work experience",
        result.skill,
    )


def _claim_question(claim: str) -> Question:
    if _IMPROVEMENT.search(claim):
        text = (
            f'Your resume says: "{claim}". How was that measured, what was the baseline, '
            f"and which part of it was your own work versus the team's?"
        )
    else:
        text = (
            f'Walk me through this from your resume: "{claim}". What was your specific role, '
            f"and what was the hardest technical decision along the way?"
        )
    return Question(text, "Verifies a specific claim on the resume", "claim")


def generate(report: MatchReport, n: int = 3) -> list[Question]:
    required_missing = [r for r in report.missing if r.importance == "required"]
    preferred_missing = [r for r in report.missing if r.importance == "preferred"]
    listed = [r for r in report.by_status("listed") if r.skill not in _LOW_SIGNAL]
    listed.sort(key=lambda r: r.importance != "required")

    required_missing.sort(key=lambda r: r.skill in _LOW_SIGNAL)
    gaps = [_missing_question(r) for r in required_missing]
    gaps += [_listed_question(r) for r in listed]
    gaps += [_missing_question(r) for r in preferred_missing]
    claims = [_claim_question(c) for c in find_claims(report)]

    extra = []
    gap = report.experience_gap
    if gap is not None and gap >= 1:
        extra.append(Question(
            f"The role asks for {report.required_years}+ years of experience and your resume adds "
            f"up to roughly {report.candidate_years:g}. What in your background makes up for the difference?",
            "Experience below the JD's stated minimum",
            "experience",
        ))
    for r in report.by_status("demonstrated")[:3]:
        extra.append(Question(
            f"Pick the most complex thing you've built with {r.skill}. What were the constraints, "
            f"and what broke in production?",
            f"Depth check on a core required skill ({r.skill})",
            r.skill,
        ))

    # Always try to mix: at least one gap and one claim, then whatever ranks next.
    picked: list[Question] = []
    if gaps:
        picked.append(gaps.pop(0))
    if claims:
        picked.append(claims.pop(0))
    for q in gaps + claims + extra:
        if len(picked) >= n:
            break
        picked.append(q)
    return picked[:n]
