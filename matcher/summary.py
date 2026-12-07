"""The 5-line recruiter summary (copy / download / paste into an ATS note)."""
from __future__ import annotations

from .scoring import MatchReport


def _join(skills: list[str], limit: int = 6) -> str:
    if not skills:
        return "none"
    shown = ", ".join(skills[:limit])
    return shown + (f" +{len(skills) - limit} more" if len(skills) > limit else "")


def recommendation(report: MatchReport) -> str:
    missing_req = [r.skill for r in report.missing if r.importance == "required"]
    if report.low_confidence:
        return "Review manually - JD lists too few concrete skills to score"
    if report.mostly_listed:
        return "Verify before screening - most skills are listed with no work evidence"
    if report.score >= 75 and not missing_req:
        return "Advance to screening call"
    if report.score >= 75:
        return f"Advance - confirm {', '.join(missing_req[:2])} on the call"
    if report.score >= 50:
        focus = missing_req[:2] or [r.skill for r in report.by_status("listed")[:2]]
        return "Screen with focus on " + (", ".join(focus) if focus else "depth of core skills")
    return "Hold - significant gaps against required skills"


def build(report: MatchReport, candidate: str, role: str) -> str:
    req_hit, req_total = report.coverage("required")
    listed_only = report.by_status("listed")
    # tag one or two skills inline; past that a single count reads better
    tag_inline = len(listed_only) <= 2

    def tag(r):
        return f"{r.skill} (listed only)" if r.status == "listed" and tag_inline else r.skill

    matched = [tag(r) for r in report.matched if r.importance == "required"]
    matched += [tag(r) for r in report.matched if r.importance == "preferred"]
    gaps = [f"{r.skill}" for r in report.missing if r.importance == "required"]
    gaps += [f"{r.skill} (nice-to-have)" for r in report.missing if r.importance == "preferred"]

    if report.candidate_years is not None and report.required_years:
        exp = f"~{report.candidate_years:g} yrs found vs {report.required_years}+ required"
        if report.experience_gap and report.experience_gap >= 1:
            exp += " (below bar)"
    elif report.candidate_years is not None:
        exp = f"~{report.candidate_years:g} yrs found (JD states no minimum)"
    elif report.required_years:
        exp = f"{report.required_years}+ yrs required; could not date candidate's roles"
    else:
        exp = "not stated in JD, not parsed from resume"

    score = "not scored" if report.low_confidence else f"{report.score}/100"
    count_note = "" if tag_inline else f"; {len(listed_only)} only listed, not used at work"

    lines = [
        f"{candidate} | {role} | Match {score} ({report.label})",
        f"Matched ({req_hit}/{req_total} required{count_note}): {_join(matched)}",
        f"Gaps: {_join(gaps)}",
        f"Experience: {exp}",
        f"Recommendation: {recommendation(report)}",
    ]
    return "\n".join(lines)
