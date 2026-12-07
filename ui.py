"""Presentation helpers for the Streamlit app: styles and small HTML components.

Everything that comes from a resume or JD goes through html.escape() before it
is put into markup - a resume containing "<b>" or "$4.2M" must render as text.
st.html is used instead of st.markdown so markdown/LaTeX parsing never kicks in.
"""
from __future__ import annotations

import base64
import html
from functools import lru_cache
from pathlib import Path

ASSETS = Path(__file__).parent / "assets"
LOGO = ASSETS / "darwinbox_mark.png"
FAVICON = ASSETS / "favicon.png"

BRAND = "#0183FF"     # sampled from the logo
PRIMARY = "#0070E0"   # darker step for text/buttons: 4.8:1 on white (brand blue is only 3.7:1)
GOOD = "#0AAC23"
WARNING = "#FBB315"
CRITICAL = "#DC3C3D"
NEUTRAL = "#9C9C9C"

CSS = """
<style>
:root {
  --db-brand: #0183FF;
  --db-primary: #0070E0;
  --db-ink: #191919;
  --db-ink-2: #5F6B7A;
  --db-line: #E3E8EF;
  --db-plane: #F6F8FB;
  --db-good: #0AAC23;
  --db-warning: #FBB315;
  --db-critical: #DC3C3D;
  --db-neutral: #9C9C9C;
}
/* top padding clears Streamlit Cloud's toolbar (Share / GitHub icons), which isn't shown locally */
[data-testid="stMainBlockContainer"], .block-container { padding-top: 4.75rem; padding-bottom: 4rem; max-width: 1240px; }
[data-testid="stSidebarContent"] { padding-top: 0.25rem; }

/* header */
.db-header { display:flex; align-items:center; gap:16px; padding:4px 0 18px; border-bottom:1px solid var(--db-line); margin-bottom:6px; }
.db-header img { width:44px; height:44px; }
.db-wordmark { font-size:21px; font-weight:600; letter-spacing:-0.2px; color:var(--db-ink); line-height:1; }
.db-wordmark span { color:var(--db-brand); }
.db-vr { width:1px; height:34px; background:var(--db-line); }
.db-title { font-size:19px; font-weight:600; color:var(--db-ink); line-height:1.2; }
.db-sub { font-size:13px; color:var(--db-ink-2); margin-top:3px; }
.db-header-right { margin-left:auto; display:flex; gap:8px; flex-wrap:wrap; justify-content:flex-end; }
.db-pill { font-size:12px; color:var(--db-ink-2); background:var(--db-plane); border:1px solid var(--db-line);
           border-radius:999px; padding:4px 10px; white-space:nowrap; }
.db-pill b { color:var(--db-ink); font-weight:600; }

/* step headings above the two input panels */
.db-step { display:flex; align-items:center; gap:10px; margin:2px 0 2px; }
.db-step-num { width:24px; height:24px; border-radius:50%; background:#E6F2FF; color:var(--db-primary);
               font-size:13px; font-weight:700; display:flex; align-items:center; justify-content:center; }
.db-step-title { font-size:16px; font-weight:600; color:var(--db-ink); }
.db-step-hint { font-size:13px; color:var(--db-ink-2); margin:2px 0 6px 34px; }

/* generic card */
.db-card { background:#fff; border:1px solid var(--db-line); border-radius:12px; padding:18px 20px;
           box-shadow:0 1px 2px rgba(16,24,40,0.04); }
.db-card-title { font-size:13px; font-weight:600; color:var(--db-ink-2); text-transform:uppercase;
                 letter-spacing:0.4px; margin-bottom:10px; }

/* result hero */
.db-candidate { display:flex; align-items:baseline; gap:10px; flex-wrap:wrap; margin:6px 0 12px; }
.db-candidate-name { font-size:22px; font-weight:650; color:var(--db-ink); }
.db-candidate-role { font-size:14px; color:var(--db-ink-2); }
.db-hero { display:grid; grid-template-columns: 1.35fr 1fr; gap:24px; align-items:center; }
.db-score-line { display:flex; align-items:baseline; gap:12px; flex-wrap:wrap; }
.db-score { font-size:56px; font-weight:650; line-height:1; color:var(--db-ink); letter-spacing:-1px; }
.db-score small { font-size:20px; font-weight:500; color:var(--db-ink-2); letter-spacing:0; }
.db-status { display:inline-flex; align-items:center; gap:6px; font-size:15px; font-weight:600; color:var(--db-ink); }
.db-meter { position:relative; height:10px; border-radius:999px; margin:18px 0 6px; }
.db-meter-fill { position:absolute; left:0; top:0; bottom:0; border-radius:999px; }
.db-meter-tick { position:absolute; top:-4px; bottom:-4px; width:2px; background:#fff; }
.db-meter-scale { position:relative; height:16px; font-size:11.5px; color:var(--db-ink-2); }
.db-meter-scale span { position:absolute; transform:translateX(-50%); white-space:nowrap; }
.db-reco { background:var(--db-plane); border:1px solid var(--db-line); border-radius:10px; padding:14px 16px; }
.db-reco-label { font-size:12px; font-weight:600; text-transform:uppercase; letter-spacing:0.4px; color:var(--db-ink-2); }
.db-reco-text { font-size:15.5px; font-weight:600; color:var(--db-ink); margin-top:4px; line-height:1.35; }
.db-reco-note { font-size:12.5px; color:var(--db-ink-2); margin-top:6px; }

/* KPI tiles */
.db-kpis { display:grid; grid-template-columns:repeat(3, 1fr); gap:14px; margin-top:14px; }
.db-kpi { background:#fff; border:1px solid var(--db-line); border-radius:12px; padding:14px 16px; }
.db-kpi-label { font-size:13px; color:var(--db-ink-2); }
.db-kpi-value { font-size:26px; font-weight:650; color:var(--db-ink); margin-top:2px; }
.db-kpi-value small { font-size:14px; font-weight:500; color:var(--db-ink-2); }
.db-kpi-sub { font-size:12.5px; color:var(--db-ink-2); margin-top:6px; display:flex; align-items:center; gap:6px; }
.db-mini { height:6px; border-radius:999px; background:#E6F2FF; margin-top:10px; overflow:hidden; }
.db-mini > div { height:100%; border-radius:999px; background:var(--db-brand); }

/* icons: shape + colour, so state never relies on colour alone */
.db-ic { width:18px; height:18px; border-radius:50%; display:inline-flex; align-items:center; justify-content:center;
         font-size:11px; font-weight:800; color:#fff; flex:none; line-height:1; }
.db-ic.good { background:var(--db-good); }
.db-ic.implied { background:var(--db-brand); }
.db-ic.warning { background:var(--db-warning); color:#0b0b0b; }
.db-ic.critical { background:var(--db-critical); }
.db-ic.neutral { background:var(--db-neutral); }

/* skill lists */
.db-legend { display:flex; gap:18px; flex-wrap:wrap; font-size:12.5px; color:var(--db-ink-2); margin:4px 0 14px; }
.db-legend > div { display:flex; align-items:center; gap:6px; }
.db-list-head { display:flex; align-items:center; justify-content:space-between; margin-bottom:6px; }
.db-list-title { font-size:15px; font-weight:600; color:var(--db-ink); }
.db-count { font-size:12px; color:var(--db-ink-2); background:var(--db-plane); border:1px solid var(--db-line);
            border-radius:999px; padding:1px 9px; }
.db-row { display:flex; align-items:flex-start; gap:10px; padding:9px 2px; border-top:1px solid #EEF1F5; }
.db-row:first-of-type { border-top:none; }
.db-row-main { min-width:0; flex:1; }
.db-row-top { display:flex; align-items:center; gap:8px; flex-wrap:wrap; }
.db-skill { font-size:14px; font-weight:600; color:var(--db-ink); }
.db-tag { font-size:11px; color:var(--db-ink-2); border:1px solid var(--db-line); border-radius:999px; padding:0 7px; }
.db-tag.req { color:var(--db-ink); border-color:#C9D3DF; }
.db-ev { font-size:12.5px; color:var(--db-ink-2); margin-top:2px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.db-empty { font-size:13px; color:var(--db-ink-2); padding:8px 2px; }

/* questions */
.db-q { display:flex; gap:14px; background:#fff; border:1px solid var(--db-line); border-radius:12px; padding:16px 18px; margin-bottom:10px; }
.db-q-num { width:28px; height:28px; border-radius:8px; background:#E6F2FF; color:var(--db-primary); font-weight:700;
            font-size:13px; display:flex; align-items:center; justify-content:center; flex:none; }
.db-q-text { font-size:14.5px; color:var(--db-ink); line-height:1.5; }
.db-q-why { font-size:12.5px; color:var(--db-ink-2); margin-top:6px; }

/* formula card */
.db-formula { font-size:14px; color:var(--db-ink); line-height:1.6; }
.db-formula code { background:var(--db-plane); border:1px solid var(--db-line); border-radius:6px; padding:1px 6px; }

/* empty state */
.db-features { display:grid; grid-template-columns:repeat(4, 1fr); gap:12px; margin-top:8px; }
.db-feature { border:1px dashed #CFD8E3; border-radius:12px; padding:14px 16px; }
.db-feature-title { font-size:14px; font-weight:600; color:var(--db-ink); }
.db-feature-text { font-size:12.5px; color:var(--db-ink-2); margin-top:4px; line-height:1.45; }

.db-footer { margin-top:36px; padding-top:14px; border-top:1px solid var(--db-line); font-size:12px; color:var(--db-ink-2);
             display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px; }

@media (max-width: 900px) {
  .db-hero, .db-kpis, .db-features { grid-template-columns: 1fr; }
  .db-header-right { display:none; }
}
</style>
"""

ICONS = {
    "demonstrated": ('good', "&#10003;"),   # check
    "inferred": ('implied', "&#8776;"),     # approx
    "listed": ('warning', "!"),
    "missing_required": ('critical', "&#10005;"),
    "missing_preferred": ('neutral', "&#10005;"),
}


def esc(text) -> str:
    return html.escape(str(text), quote=True)


def icon(kind: str, title: str = "") -> str:
    cls, glyph = ICONS[kind]
    return f'<span class="db-ic {cls}" title="{esc(title)}" aria-hidden="true">{glyph}</span>'


@lru_cache(maxsize=1)
def logo_uri() -> str:
    data = base64.b64encode(LOGO.read_bytes()).decode()
    return f"data:image/png;base64,{data}"


def header() -> str:
    return f"""
<div class="db-header">
  <img src="{logo_uri()}" alt="darwinbox logo">
  <div class="db-wordmark">darwin<span>box</span></div>
  <div class="db-vr"></div>
  <div>
    <div class="db-title">Resume &harr; JD Matcher</div>
    <div class="db-sub">Screen a candidate against a job description in under a minute</div>
  </div>
  <div class="db-header-right">
    <div class="db-pill"><b>Local scoring</b> &middot; no API key needed</div>
    <div class="db-pill">PDF &middot; DOCX &middot; TXT</div>
  </div>
</div>"""


def step(num: int, title: str, hint: str) -> str:
    return f"""
<div class="db-step"><div class="db-step-num">{num}</div><div class="db-step-title">{esc(title)}</div></div>
<div class="db-step-hint">{esc(hint)}</div>"""


def empty_state() -> str:
    items = [
        ("Honest match score", "Weighted by required vs nice-to-have, and by whether a skill was actually used at work."),
        ("Exact skill gaps", "Matched and missing skills, each traced to the resume line it came from."),
        ("3 screening questions", "Aimed at the gaps and at specific claims worth checking on the call."),
        ("5-line summary", "Ready to copy into the ATS, or download with the full report."),
    ]
    cards = "".join(
        f'<div class="db-feature"><div class="db-feature-title">{t}</div><div class="db-feature-text">{d}</div></div>'
        for t, d in items
    )
    return f'<div class="db-features">{cards}</div>'


def _meter_colours(report) -> tuple[str, str, str]:
    """(fill, track, status icon kind) - the fill carries severity, the track is a light step of the same hue."""
    if report.score >= 75:
        return BRAND, "#D6EAFF", "demonstrated"
    if report.score >= 50:
        return WARNING, "#FEEFC7", "listed"
    return CRITICAL, "#F8D9D9", "missing_required"


def score_hero(report, candidate: str, role: str, recommendation: str) -> str:
    who = (
        f'<div class="db-candidate"><div class="db-candidate-name">{esc(candidate)}</div>'
        f'<div class="db-candidate-role">for {esc(role)}</div></div>'
    )
    if report.low_confidence:
        left = f"""
  <div class="db-score-line"><div class="db-score">&ndash;</div>
    <div class="db-status">{icon('missing_preferred')} Not scored</div></div>
  <div class="db-meter" style="background:#ECEFF3"></div>
  <div class="db-reco-note">Only {len(report.results)} skill(s) recognised in the JD &mdash; too few to score fairly.
  Add skills under <b>Extra must-have skills</b> in the sidebar.</div>"""
    else:
        fill, track, kind = _meter_colours(report)
        ticks = "".join(f'<div class="db-meter-tick" style="left:calc({t}% - 1px)"></div>' for t in (50, 75))
        scale = (
            '<span style="left:25%">Weak</span>'
            '<span style="left:62.5%">Partial</span>'
            '<span style="left:87.5%">Strong</span>'
        )
        tooltip = f"{report.earned:g} of {report.possible:g} weighted points = {report.score}%"
        left = f"""
  <div class="db-score-line">
    <div class="db-score">{report.score}<small>/100</small></div>
    <div class="db-status">{icon(kind)} {esc(report.label)}</div>
  </div>
  <div class="db-meter" style="background:{track}" title="{esc(tooltip)}" role="meter"
       aria-valuemin="0" aria-valuemax="100" aria-valuenow="{report.score}" aria-label="Match score">
    <div class="db-meter-fill" style="width:{report.score}%; background:{fill}"></div>{ticks}
  </div>
  <div class="db-meter-scale">{scale}</div>"""

    reco = f"""
  <div class="db-reco">
    <div class="db-reco-label">Recommendation</div>
    <div class="db-reco-text">{esc(recommendation)}</div>
    <div class="db-reco-note">Based on {len(report.results)} skills found in the JD. See <b>How this was scored</b> for every point.</div>
  </div>"""
    return f'{who}<div class="db-card"><div class="db-hero"><div>{left}</div>{reco}</div></div>'


def _ratio_tile(label: str, hit: int, total: int) -> str:
    if not total:
        return (f'<div class="db-kpi"><div class="db-kpi-label">{label}</div>'
                f'<div class="db-kpi-value">&ndash;</div><div class="db-kpi-sub">None listed in the JD</div></div>')
    pct = round(100 * hit / total)
    return f"""
<div class="db-kpi" title="{hit} of {total} matched">
  <div class="db-kpi-label">{label}</div>
  <div class="db-kpi-value">{hit}<small> / {total}</small></div>
  <div class="db-mini"><div style="width:{pct}%"></div></div>
  <div class="db-kpi-sub">{pct}% covered</div>
</div>"""


def kpi_row(report) -> str:
    req_hit, req_total = report.coverage("required")
    pref_hit, pref_total = report.coverage("preferred")

    if report.candidate_years is None:
        exp_value, exp_sub = "&ndash;", "No dated roles found in work history"
    else:
        exp_value = f"{report.candidate_years:g}<small> yrs</small>"
        if report.required_years is None:
            exp_sub = "JD states no minimum"
        elif report.experience_gap is not None and report.experience_gap >= 1:
            exp_sub = f"{icon('listed')} Below the {report.required_years}+ yrs asked for"
        else:
            exp_sub = f"{icon('demonstrated')} Meets the {report.required_years}+ yrs asked for"
    exp = f"""
<div class="db-kpi" title="Approximate - summed from date ranges in the work history, overlaps merged">
  <div class="db-kpi-label">Experience (approx.)</div>
  <div class="db-kpi-value">{exp_value}</div>
  <div class="db-kpi-sub">{exp_sub}</div>
</div>"""
    return (f'<div class="db-kpis">{_ratio_tile("Required skills matched", req_hit, req_total)}'
            f'{_ratio_tile("Nice-to-have matched", pref_hit, pref_total)}{exp}</div>')


def legend() -> str:
    items = [
        ("demonstrated", "Used in work or projects"),
        ("inferred", "Implied by a related skill"),
        ("listed", "Only in a skills list"),
        ("missing_required", "Missing (required)"),
        ("missing_preferred", "Missing (nice-to-have)"),
    ]
    return '<div class="db-legend">' + "".join(f"<div>{icon(k)} {t}</div>" for k, t in items) + "</div>"


def _tag(importance: str) -> str:
    if importance == "required":
        return '<span class="db-tag req">Required</span>'
    return '<span class="db-tag">Nice-to-have</span>'


def skill_list(title: str, results, empty_text: str) -> str:
    rows = []
    for r in results:
        if r.status == "missing":
            kind = "missing_required" if r.importance == "required" else "missing_preferred"
            detail = f"Related on resume: {', '.join(r.adjacent)}" if r.adjacent else "Not found on the resume"
        else:
            kind = r.status
            detail = r.evidence
        rows.append(f"""
<div class="db-row">
  {icon(kind)}
  <div class="db-row-main">
    <div class="db-row-top"><span class="db-skill">{esc(r.skill)}</span>{_tag(r.importance)}</div>
    <div class="db-ev" title="{esc(detail)}">{esc(detail)}</div>
  </div>
</div>""")
    body = "".join(rows) or f'<div class="db-empty">{esc(empty_text)}</div>'
    return f"""
<div class="db-card">
  <div class="db-list-head"><div class="db-list-title">{esc(title)}</div><div class="db-count">{len(results)}</div></div>
  {body}
</div>"""


def question_cards(qs) -> str:
    return "".join(
        f"""
<div class="db-q">
  <div class="db-q-num">Q{i}</div>
  <div><div class="db-q-text">{esc(q.text)}</div><div class="db-q-why">Why this question: {esc(q.reason)}</div></div>
</div>"""
        for i, q in enumerate(qs, start=1)
    )


def formula(report) -> str:
    return f"""
<div class="db-card db-formula">
  <div class="db-card-title">Formula</div>
  Score = points earned &divide; points possible = <code>{report.earned:g} &divide; {report.possible:g}</code>
  = <b>{report.score}%</b><br>
  Weight: required <code>2</code>, nice-to-have <code>1</code> &nbsp;&middot;&nbsp;
  Credit: used in work <code>1.0</code>, implied <code>0.8</code>, listed only <code>0.6</code>, missing <code>0</code><br>
  Bands: 75+ strong, 50&ndash;74 partial, below 50 weak. Skills come from a fixed dictionary, not an LLM,
  so the same inputs always give the same score.
</div>"""


def footer() -> str:
    return """
<div class="db-footer">
  <div>Resume &harr; JD Matcher &middot; prototype for the Darwinbox FDE take-home (Challenge #1)</div>
  <div>Scoring runs locally &middot; files are not stored</div>
</div>"""
