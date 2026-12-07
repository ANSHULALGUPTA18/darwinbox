"""Light-weight section detection for JDs and resumes.

Both are semi-structured: a JD has "Requirements" vs "Nice to have", a resume
has "Skills" vs "Experience". Knowing which section a skill came from is what
lets the scorer tell "must have" from "bonus" and "listed" from "actually used".
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# ---------------------------------------------------------------- JD

_PREFERRED_HEADINGS = (
    "nice to have", "nice-to-have", "good to have", "good-to-have", "preferred",
    "bonus", "desirable", "optional", "plus", "would be great", "extra credit",
)
_REQUIRED_HEADINGS = (
    "requirement", "must have", "must-have", "qualification", "what you'll need",
    "what you need", "what we're looking for", "what we are looking for",
    "who you are", "you have", "you bring", "skills", "required", "minimum",
    "experience", "tech stack", "technologies", "responsibilit", "what you'll do",
    "what you will do", "the role", "role overview", "key result",
)
_IGNORED_HEADINGS = (
    "about us", "about the company", "who we are", "benefits", "perks",
    "what we offer", "why join", "compensation", "equal opportunity", "location",
)

# inline phrases that downgrade a single line, e.g. "Kafka experience is a plus"
_PREFERRED_INLINE = re.compile(
    r"\b(nice[\s-]to[\s-]have|good[\s-]to[\s-]have|is a plus|a big plus|bonus|preferred|"
    r"preferably|ideally|not required|desirable|optional)\b",
    re.IGNORECASE,
)


def _heading_text(line: str) -> str | None:
    """Return the normalised heading if `line` looks like one, else None."""
    raw = line.strip()
    stripped = raw.strip("#*").strip()
    if not stripped or len(stripped) > 50 or stripped.startswith("-"):
        return None
    if stripped.endswith(":"):
        return stripped[:-1].strip().lower()
    if raw.startswith("#"):  # markdown heading pasted from a careers page
        return stripped.lower()
    # short Title Case / UPPER CASE line without sentence punctuation,
    # e.g. "Nice To Have" or "REQUIREMENTS". Lower-case lines are content.
    words = stripped.split()
    if len(words) <= 5 and not re.search(r"[.,;!?]$", stripped):
        if stripped.isupper() or stripped.istitle():
            return stripped.lower()
    return None


def _classify_jd_heading(heading: str) -> str | None:
    if any(k in heading for k in _IGNORED_HEADINGS):
        return "ignore"
    # check preferred first: "Preferred qualifications" contains "qualification"
    if any(k in heading for k in _PREFERRED_HEADINGS):
        return "preferred"
    if any(k in heading for k in _REQUIRED_HEADINGS):
        return "required"
    return None


@dataclass
class JDLine:
    text: str
    importance: str  # "required" | "preferred" | "ignore"


def split_jd(jd_text: str) -> tuple[list[JDLine], bool]:
    """Tag every JD line with how much it matters.

    Returns (lines, found_structure). If no headings are recognised at all we
    treat the whole JD as required - better to over-weight than to quietly
    drop requirements.
    """
    current = "required"
    found_structure = False
    out: list[JDLine] = []
    for raw in jd_text.splitlines():
        line = raw.strip()
        if not line:
            continue
        heading = _heading_text(line)
        if heading:
            kind = _classify_jd_heading(heading)
            if kind:
                current = kind
                found_structure = True
                # headings like "Skills: Python, SQL" carry content too
                if ":" in line and line.split(":", 1)[1].strip():
                    out.append(JDLine(line.split(":", 1)[1], current))
                continue
        importance = current
        if importance == "required" and _PREFERRED_INLINE.search(line):
            importance = "preferred"
        out.append(JDLine(line, importance))
    return out, found_structure


def guess_job_title(jd_text: str) -> str:
    for line in jd_text.splitlines()[:8]:
        m = re.match(r"\s*(?:job\s+)?(?:title|role|position)\s*[:\-]\s*(.+)", line, re.IGNORECASE)
        if m:
            return m.group(1).strip()[:80]
    for line in jd_text.splitlines():
        line = line.strip().strip("#*").strip()
        if line and len(line) <= 70 and not line.endswith((".", ":")):
            return line
    return "this role"


# ---------------------------------------------------------------- resume

RESUME_SECTIONS = {
    "skills": ("skills", "technical skills", "key skills", "core competencies", "technologies",
               "tech stack", "tools", "tools & technologies", "competencies", "expertise"),
    "experience": ("experience", "work experience", "professional experience", "employment",
                   "employment history", "work history", "career history", "internships",
                   "internship"),
    "projects": ("projects", "personal projects", "key projects", "academic projects",
                 "selected projects", "side projects"),
    "education": ("education", "academic background", "academics", "qualifications"),
    "certifications": ("certifications", "certificates", "courses", "training", "licenses"),
    "summary": ("summary", "professional summary", "profile", "objective", "about me",
                "career objective", "overview"),
    "other": ("achievements", "awards", "publications", "interests", "hobbies", "languages",
              "volunteering", "extracurricular", "leadership", "positions of responsibility"),
}

_ALL_RESUME_HEADINGS = {name for names in RESUME_SECTIONS.values() for name in names}

# sections where a skill mention counts as evidence of real use
EVIDENCE_SECTIONS = {"experience", "projects"}


def _resume_section_for(line: str) -> tuple[str | None, str]:
    """Return (section, trailing content) if `line` is a resume heading."""
    heading = _heading_text(line)
    rest = ""
    if heading is None:
        bare = line.strip().rstrip(":").lower()
        if bare in _ALL_RESUME_HEADINGS:
            heading = bare
        else:
            # "SKILLS | Python, SQL" / "Technical Skills: Python, SQL" one-liners
            m = re.match(r"\s*([A-Za-z &]{3,30}?)\s*[:|]\s*(\S.*)", line)
            if not m:
                return None, ""
            heading, rest = m.group(1).strip().lower(), m.group(2).strip()
    heading = re.sub(r"[^a-z &]", "", heading).strip()
    for section, names in RESUME_SECTIONS.items():
        if heading in names:
            return section, rest
    return None, ""


def split_resume(text: str) -> dict[str, str]:
    """Split a resume into {section: text}. Text before any heading is 'header'."""
    sections: dict[str, list[str]] = {"header": []}
    current = "header"
    for line in text.splitlines():
        section, rest = _resume_section_for(line)
        # "Tools: Docker, AWS" inside a job entry belongs to that job, and
        # "Languages: Python, Go" inside Skills is a sub-label, not the
        # spoken-languages section
        if section and rest and current in EVIDENCE_SECTIONS | {"skills"}:
            section = None
        if section:
            current = section
            sections.setdefault(current, [])
            if rest:
                sections[current].append(rest)
            continue
        sections.setdefault(current, []).append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items() if "\n".join(v).strip()}


def guess_candidate_name(text: str) -> str:
    for line in text.splitlines()[:5]:
        # name is often first on a "Name | email | phone" line
        line = re.split(r"\s[|\-,]\s|\s{3,}", line.strip())[0].strip()
        if not line or "@" in line or any(ch.isdigit() for ch in line):
            continue
        words = line.split()
        if 2 <= len(words) <= 4 and all(re.fullmatch(r"[A-Za-z.'\-]+", w) for w in words):
            # "Curriculum Vitae" / "Resume" aren't names
            if line.lower() not in {"curriculum vitae", "resume", "my resume"}:
                return line.title() if line.isupper() else line
    return "Candidate"


# ---------------------------------------------------------------- sanity checks

_JD_PHRASES = re.compile(
    r"\b(we are looking for|we're looking for|you will|you'll be|what you'll do|"
    r"responsibilities|requirements|nice to have|apply now|equal opportunity employer)\b",
    re.IGNORECASE,
)


def resume_sanity_warnings(text: str) -> list[str]:
    warnings = []
    signals = 0
    if re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text):
        signals += 1
    if re.search(r"(\+?\d[\d\s\-()]{8,}\d)", text):
        signals += 1
    sections = split_resume(text)
    signals += len({"experience", "education", "skills", "projects"} & sections.keys())
    if signals < 2:
        warnings.append(
            "This doesn't look much like a resume (no contact details or usual sections found). "
            "Double-check the right file was uploaded."
        )
    if len(_JD_PHRASES.findall(text)) >= 3:
        warnings.append(
            "The resume reads like a job description. Were the resume and JD swapped?"
        )
    return warnings
