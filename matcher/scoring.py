"""The match score.

score = sum(weight * credit) / sum(weight) over every skill the JD asks for

  weight: required = 2, preferred = 1
  credit: 1.0  used in Experience / Projects ("demonstrated")
          0.8  not named, but implied by a demonstrated skill (PostgreSQL -> SQL)
          0.6  only appears in a Skills list / summary, never in actual work
          0.0  not found

Every number on screen comes out of this table, so the recruiter can always
see why a candidate got the score they got.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import experience
from .sections import EVIDENCE_SECTIONS, split_jd, split_resume
from .skills import adjacent_to, category_of, extract_skills, find_skill, implied_by

WEIGHTS = {"required": 2.0, "preferred": 1.0}
MIN_JD_SKILLS = 3  # below this the JD is too thin to score honestly
CREDITS = {"demonstrated": 1.0, "inferred": 0.8, "listed": 0.6, "missing": 0.0}

STATUS_LABELS = {
    "demonstrated": "Matched - used in work",
    "inferred": "Matched - implied",
    "listed": "Listed only",
    "missing": "Missing",
}


@dataclass
class SkillResult:
    skill: str
    category: str
    importance: str
    status: str
    evidence: str = ""
    adjacent: list[str] = field(default_factory=list)

    @property
    def weight(self) -> float:
        return WEIGHTS[self.importance]

    @property
    def credit(self) -> float:
        return CREDITS[self.status]

    @property
    def points(self) -> float:
        return self.weight * self.credit

    @property
    def matched(self) -> bool:
        return self.status != "missing"


@dataclass
class MatchReport:
    score: int
    results: list[SkillResult]
    earned: float
    possible: float
    required_years: int | None
    candidate_years: float | None
    date_ranges: list[str]
    resume_sections: dict[str, str]
    notes: list[str] = field(default_factory=list)

    def by_status(self, *statuses: str) -> list[SkillResult]:
        return [r for r in self.results if r.status in statuses]

    @property
    def matched(self) -> list[SkillResult]:
        return [r for r in self.results if r.matched]

    @property
    def missing(self) -> list[SkillResult]:
        return self.by_status("missing")

    def coverage(self, importance: str) -> tuple[int, int]:
        group = [r for r in self.results if r.importance == importance]
        return sum(r.matched for r in group), len(group)

    @property
    def mostly_listed(self) -> bool:
        """Most matches come from a skills list rather than real work - keyword stuffing."""
        matched = self.matched
        listed = [r for r in matched if r.status == "listed"]
        return len(matched) >= 4 and len(listed) / len(matched) >= 0.5

    @property
    def low_confidence(self) -> bool:
        return len(self.results) < MIN_JD_SKILLS

    @property
    def label(self) -> str:
        if self.low_confidence:
            return "Low confidence - JD too vague"
        if self.score >= 75:
            return "Strong match"
        if self.score >= 50:
            return "Partial match"
        return "Weak match"

    @property
    def experience_gap(self) -> float | None:
        if self.required_years is None or self.candidate_years is None:
            return None
        return round(self.required_years - self.candidate_years, 1)


def _snippet(text: str, start: int, end: int, width: int = 60) -> str:
    """The line around a match, trimmed to something that fits in a table cell."""
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", end)
    line_end = len(text) if line_end == -1 else line_end
    line = text[line_start:line_end].strip(" -")
    if len(line) <= width * 2:
        return line
    rel = start - line_start
    lo = max(0, rel - width)
    return ("..." if lo else "") + line[lo:rel + width].strip() + "..."


def _jd_requirements(jd_text: str, extra_skills: list[str]) -> tuple[dict[str, str], bool]:
    """{skill: 'required' | 'preferred'} from the JD."""
    lines, structured = split_jd(jd_text)
    wanted: dict[str, str] = {}  # insertion order = order the JD mentions them
    for line in lines:
        if line.importance == "ignore":
            continue
        found = extract_skills(line.text, extra_skills)
        for skill in sorted(found, key=lambda s: find_skill(s, line.text).start()):
            # a skill mentioned as required anywhere stays required
            if wanted.get(skill) != "required":
                wanted[skill] = line.importance
    for skill in extra_skills:
        wanted[skill] = "required"  # recruiter typed it in, treat it as must-have
    return wanted, structured


def _locate_in_resume(skill: str, sections: dict[str, str]) -> tuple[str, str]:
    """Return (status, evidence snippet) for a skill named directly in the resume."""
    listed_hit = None
    for name, body in sections.items():
        m = find_skill(skill, body)
        if not m:
            continue
        snippet = _snippet(body, m.start(), m.end())
        if name in EVIDENCE_SECTIONS:
            return "demonstrated", f"{name.title()}: {snippet}"
        listed_hit = listed_hit or f"{name.title()}: {snippet}"
    if listed_hit:
        return "listed", listed_hit
    return "missing", ""


def analyse(resume_text: str, jd_text: str, extra_skills: list[str] | None = None) -> MatchReport:
    extra_skills = extra_skills or []
    wanted, structured = _jd_requirements(jd_text, extra_skills)
    original_sections = sections = split_resume(resume_text)

    # only count dates from work history, otherwise a 4-year degree becomes 4 years' experience
    exp_text = sections.get("experience") or "\n".join(
        body for name, body in sections.items() if name not in {"education", "certifications"}
    )
    years, ranges = experience.resume_years(exp_text)

    notes = []
    if not EVIDENCE_SECTIONS & sections.keys():
        # can't tell "listed" from "used" - give the benefit of the doubt
        # rather than penalise an unusual resume layout
        sections = {"experience": resume_text}
        notes.append(
            "No Experience/Projects headings were found in the resume, so every skill "
            "mention is treated as real usage. The score may be optimistic."
        )
    if not structured:
        notes.append(
            "The JD has no 'Requirements' / 'Nice to have' style headings, so every skill "
            "in it is treated as required."
        )

    resume_skills = extract_skills(resume_text, extra_skills)
    demonstrated = {s for s in resume_skills if _locate_in_resume(s, sections)[0] == "demonstrated"}
    implied = implied_by(demonstrated)

    results = []
    for skill, importance in wanted.items():
        status, evidence = _locate_in_resume(skill, sections)
        if status == "listed" and skill in implied:
            # named in the skills list *and* backed by real work with a tool that needs it
            status = "demonstrated"
            evidence = f"{evidence} (used via {implied[skill]})"
        elif status == "missing" and skill in implied:
            status = "inferred"
            evidence = f"Implied by {implied[skill]}"
        result = SkillResult(skill, category_of(skill), importance, status, evidence)
        if status == "missing":
            result.adjacent = adjacent_to(skill, resume_skills)
        results.append(result)

    # required before preferred; within each, keep the JD's own order
    results.sort(key=lambda r: r.importance != "required")

    possible = sum(r.weight for r in results)
    earned = sum(r.points for r in results)
    score = round(100 * earned / possible) if possible else 0

    if len(results) < MIN_JD_SKILLS:
        notes.append(
            f"Only {len(results)} skill(s) were recognised in the JD, so the score is low-confidence. "
            "Add any missing ones under 'Extra must-have skills'."
        )

    report = MatchReport(
        score=score,
        results=results,
        earned=round(earned, 2),
        possible=possible,
        required_years=experience.required_years(jd_text),
        candidate_years=years,
        date_ranges=ranges,
        resume_sections=original_sections,
        notes=notes,
    )
    if report.mostly_listed:
        listed = len(report.by_status("listed"))
        notes.append(
            f"{listed} of {len(report.matched)} matched skills appear only in a skills list or "
            "summary, with no work or project backing them. Treat the score as an upper bound."
        )
    return report
