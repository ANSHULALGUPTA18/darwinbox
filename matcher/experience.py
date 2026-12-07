"""Years-of-experience: what the JD asks for vs. what the resume's dates add up to.

This is a sanity flag shown next to the score, not part of it. Date parsing on
free text is too fuzzy to let it move the number.
"""
from __future__ import annotations

import re
from datetime import date

_MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}
_MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
_DATE = rf"(?:{_MONTH}\s*'?\d{{2,4}}|\d{{1,2}}\s*/\s*\d{{4}}|\d{{4}})"
_END = rf"(?:{_DATE}|present|current|now|till date|to date|today|ongoing)"
_RANGE = re.compile(rf"({_DATE})\s*(?:-|to|until)\s*({_END})", re.IGNORECASE)

_JD_YEARS = re.compile(
    r"(\d{1,2})\s*\+?\s*(?:(?:-|to)\s*\d{1,2}\s*\+?\s*)?(?:years?|yrs?)\b"
    r"(?:\s+of)?[^.\n]{0,40}?\b(?:experience|exp)\b",
    re.IGNORECASE,
)
_JD_YEARS_ALT = re.compile(
    r"\b(?:experience|exp)\b[^.\n]{0,25}?(\d{1,2})\s*\+?\s*(?:years?|yrs?)\b", re.IGNORECASE
)


def required_years(jd_text: str) -> int | None:
    """Minimum years the JD asks for, or None if it doesn't say."""
    hits = [int(m.group(1)) for m in _JD_YEARS.finditer(jd_text)]
    hits += [int(m.group(1)) for m in _JD_YEARS_ALT.finditer(jd_text)]
    hits = [h for h in hits if 0 < h <= 25]
    # "3+ years Python, 5+ years overall" -> the bigger one is the real bar
    return max(hits) if hits else None


def _to_month_index(token: str, today: date) -> int | None:
    token = token.strip().lower()
    if token in {"present", "current", "now", "till date", "to date", "today", "ongoing"}:
        return today.year * 12 + today.month
    m = re.match(r"([a-z]+)\.?\s*'?(\d{2,4})", token)
    if m:
        month = _MONTHS.get(m.group(1)[:3])
        year = int(m.group(2))
        if year < 100:
            year += 2000
        if month:
            return year * 12 + month
    m = re.match(r"(\d{1,2})\s*/\s*(\d{4})", token)
    if m and 1 <= int(m.group(1)) <= 12:
        return int(m.group(2)) * 12 + int(m.group(1))
    m = re.fullmatch(r"\d{4}", token)
    if m:
        # bare years: assume mid-year on both ends so "2019 - 2021" = 2 years
        return int(token) * 12 + 6
    return None


def resume_years(text: str, today: date | None = None) -> tuple[float | None, list[str]]:
    """Total years covered by date ranges, with overlaps merged.

    Pass only the experience section if you have it - otherwise college
    years get counted as work.
    """
    today = today or date.today()
    now_idx = today.year * 12 + today.month
    spans, labels = [], []
    for m in _RANGE.finditer(text):
        start = _to_month_index(m.group(1), today)
        end = _to_month_index(m.group(2), today)
        if start is None or end is None:
            continue
        end = min(end, now_idx)  # bare "2026" is treated as mid-year, which may be in the future
        if end < start or start < 1970 * 12:
            continue
        spans.append((start, end))
        labels.append(m.group(0))

    if not spans:
        return None, []

    spans.sort()
    merged = [list(spans[0])]
    for s, e in spans[1:]:
        if s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    months = sum(e - s for s, e in merged)
    return round(months / 12, 1), labels
