# Resume vs JD Matcher

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://darwinbox-kah4aktvuihpt6fqtdiych.streamlit.app)

**Live app:** https://darwinbox-kah4aktvuihpt6fqtdiych.streamlit.app
**Demo video (2 min):** https://www.loom.com/share/841a222c15964b62888a48912b793a73
**Source code:** https://github.com/ANSHULALGUPTA18/darwinbox

A Streamlit app where a recruiter uploads a resume (PDF / DOCX / TXT), pastes a job description, and gets back:

- a **match score** they can trace back to individual skills, with no black-box number
- **matched vs missing skills**, plus *how* each match was found (used at work, implied, or only listed)
- **3 screening questions** aimed at the gaps and at specific claims on the resume
- a **5-line summary** to copy or download, along with a full JSON report

It runs fully offline with no API key. An LLM is optional and only used to rephrase the questions.

**Try it in 10 seconds:** open the live app, pick a scenario from **"Load a test scenario"** in the sidebar and click **Analyse match**. The edge cases (scanned PDF, corrupted file, keyword-stuffed resume...) are in the same list.

### Screenshots

| Match score, KPIs and skill breakdown | Screening questions |
|---|---|
| ![Results](docs/screenshots/02_results_skills.png) | ![Questions](docs/screenshots/03_screening_questions.png) |

| Upload screen | Keyword-stuffed resume flagged |
|---|---|
| ![Home](docs/screenshots/01_home.png) | ![Keyword stuffing](docs/screenshots/04_keyword_stuffed_summary.png) |

### Where things are in this repo

| Deliverable from the brief | Location |
|---|---|
| Working prototype | [Live app](https://darwinbox-kah4aktvuihpt6fqtdiych.streamlit.app) · run locally with `streamlit run app.py` |
| Demo recording (normal run + edge case) | [Loom video](https://www.loom.com/share/841a222c15964b62888a48912b793a73) |
| Self-created test data | [`test_data/`](test_data/) (realistic resumes, broken edge-case files, 5 JDs) |
| Write-up: problem breakdown, edge cases, what's next | This README, sections below |
| Tests | [`tests/`](tests/) (94 tests, including headless UI tests) |

---

## Running it

```bash
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The fastest way to see it working is the **"Load a test scenario"** dropdown in the sidebar. It loads one of the sample resume + JD pairs from `test_data/`, including the broken files.

Optional: to have an LLM polish the screening questions, get a free key from console.groq.com and either set `GROQ_API_KEY` in your environment or paste it in the sidebar after switching on "Polish questions with an LLM".

### Tests

```bash
pip install -r requirements-dev.txt
pytest
```

94 tests. They cover the parser on every edge-case file, skill matching (aliases and false positives), the scoring maths, experience parsing, LLM output validation and the realistic resumes below. `tests/test_app.py` also drives the Streamlit UI headlessly through every sample scenario.

To regenerate the test data:

```bash
python scripts/make_realistic_resumes.py   # formatted PDF + DOCX resumes
python scripts/make_test_data.py           # simple resumes + broken/edge-case files
```

---

## Test data

Everything in `test_data/` was created for this project, and all people, companies and contact details are fictional. Each resume is there to test a specific situation.

**Realistic resumes.** These are formatted like real resumes, with a name header, section rules, bold job titles, right-aligned dates, wrapped bullets and a Word file with a skills table:

| Resume | Tests | Best-fit JD |
|---|---|---|
| `vikram_nair_solutions_engineer.pdf` | Integrations + LLM work; customer-facing evidence written as "discovery calls" | Forward Deployed Engineer |
| `ananya_kulkarni_senior_backend.pdf` | Strong senior candidate who used **GCP, not AWS**, so the gap is shown with a related skill | Senior Backend Engineer |
| `mohammed_faizan_frontend.pdf` | Strong frontend candidate; the same resume scores weak against the backend JD | Frontend Engineer |
| `rohan_kapoor_devops.pdf` | Neighbouring role: strong infrastructure skills, no backend frameworks | Senior Backend Engineer |
| `kunal_joshi_keyword_stuffed.pdf` | Lists 30 skills, has 1.5 years in support with none of them used at work | Senior Backend Engineer |
| `divya_menon_data_analyst.docx` | Word format, skills table in the middle of the document | Data Analyst |

**Simple and edge-case files.** These come from `make_test_data.py`: plain-text resumes, a two-column PDF, a resume with no headings, and the broken files listed under edge cases.

**JDs.** `backend_engineer.txt`, `forward_deployed_engineer.txt`, `frontend_engineer.txt`, `data_analyst.txt`, plus `vague_jd.txt` for the low-confidence case.

---

## How I broke the problem down

The brief has five acceptance criteria. I treated each one as a module with a single job and kept the UI thin:

| Step | Module | What it does |
|---|---|---|
| 1. Ingest | `matcher/extract.py` | file bytes → clean text, or a clear reason why not |
| 2. Understand | `matcher/sections.py` | JD → required vs nice-to-have lines; resume → Skills / Experience / Projects / Education |
| 3. Match | `matcher/skills.py` | ~100-skill dictionary with aliases (k8s → Kubernetes, postgres → PostgreSQL) |
| 4. Score | `matcher/scoring.py` | weighted, evidence-aware score; every point is in a table |
| 5. Ask | `matcher/questions.py` | 3 questions from gaps + resume claims (`llm.py` optionally rephrases them) |
| 6. Export | `matcher/summary.py` | exactly 5 lines, plus a JSON report |

### The key decision: no LLM in the scoring

The brief asks for an "honest" score with "no fake hardcoded numbers". If an LLM decides the score, the same resume can get 72 today and 81 tomorrow, and nobody can explain the difference. So:

- **Skills are found with a curated dictionary + regex.** It's deterministic, it runs with no key, and every match points at the line of the resume it came from.
- **The LLM (optional) only rewrites wording.** The *targets* of the questions (which gap or which claim) come from the rule-based logic. The LLM output is validated. It must be JSON, have exactly 3 questions, keep the same targets, and still name the skill. If any check fails it's thrown away and the rule-based questions are shown, with a note saying why.

The trade-off is that a skill missing from the dictionary is invisible. The "Extra must-have skills" box in the sidebar covers that, so the recruiter can add things like Salesforce or Workday by hand.

### Scoring

```
score = Σ(weight × credit) / Σ(weight)

weight:  required = 2     nice-to-have = 1
credit:  1.0  used in Experience / Projects
         0.8  not named, but implied by a skill they did use (PostgreSQL ⇒ SQL, FastAPI ⇒ Python)
         0.6  only appears in a Skills list / summary
         0.0  not found
```

The "listed only" credit is the part I care about most. A resume that lists Kafka under Skills but never mentions it in any job shouldn't score the same as one that says "built the Kafka pipeline for order events". The UI shows which one it is, and it becomes a screening question.

Required vs nice-to-have comes from JD headings ("Requirements", "Nice to have", "Preferred", ...) and from inline phrases ("Kafka is a plus"). Sections like "About us" and "Benefits" are ignored, so "free Kubernetes training" in the perks doesn't become a requirement.

Years of experience are shown **next to** the score, not inside it. Date ranges are pulled from the work history only, so a 4-year degree doesn't count as 4 years of experience, and overlapping jobs are merged. Parsing free-text dates is fuzzy enough that I didn't want it moving the number.

---

## Edge cases tested

All of these are in `test_data/resumes/` and selectable from the sidebar.

| Case | File | What happens |
|---|---|---|
| Empty file | `edge_empty_file.pdf` | "The file is empty (0 bytes)" |
| Scanned / image-only PDF | `edge_scanned_image_only.pdf` | Detected (images but no text layer). Suggests pasting the text instead |
| Password-protected PDF | `edge_password_protected.pdf` | "Ask for an unlocked copy" |
| Corrupted / truncated PDF | `edge_corrupted_truncated.pdf` | Clear error, no stack trace |
| .docx renamed to .pdf | `edge_renamed_not_a_pdf.pdf` | Caught by checking the PDF header, not the extension |
| Blank PDF | `edge_blank_page.pdf` | "Contains no text" |
| Two-column resume | `sneha_iyer_ml_two_column.pdf` | Naive extraction glues the sidebar onto experience bullets ("PyTorch, that caught 40+ regressions"). The parser finds the column gutter and reads each column separately |
| No section headings | `karthik_rao_no_headings.txt` | Scored, with a note that "listed vs used" can't be told apart |
| JD uploaded as the resume | `edge_jd_uploaded_as_resume.txt` | Warns that the inputs look swapped |
| Vague JD ("rockstar developer") | `jds/vague_jd.txt` | Not scored. Marked low-confidence instead of showing a misleading 0/100 |
| Words that look like skills | unit tests | "go-to person", "go-live", "R&D", "react to feedback", "the rest of the team" don't match Go / R / React / REST |
| Bullet symbols extracted as `(cid:127)` | realistic PDFs | pdfminer can't map some bullet glyphs and outputs `(cid:NNN)`, which leaked into the questions. It's now cleaned during extraction |
| Keyword-stuffed resume | `kunal_joshi_keyword_stuffed.pdf` | All 10 required skills "match", but only from the skills list. Scores 60, not 100. Flagged as "treat the score as an upper bound", with the recommendation "verify before screening" |
| Skills table in a DOCX | `divya_menon_data_analyst.docx` | Body is read in document order. Reading paragraphs first and tables last had put the skills table under Certifications |
| Trivial skills | `mohammed_faizan_frontend.pdf` | "Git" only in the skills list still counts in the score, but never uses up one of the 3 questions |
| Missing inputs, tiny JD, short pasted resume | UI tests | Inline validation messages |

Sample pairs and their scores. They're ordered the way a human reviewer would order them:

| Resume | JD | Score |
|---|---|---|
| Vikram – solutions engineer | Forward Deployed Engineer | 96 Strong |
| Faizan – frontend | Frontend Engineer | 96 Strong |
| Divya – data analyst (DOCX) | Data Analyst | 93 Strong |
| Priya – 5 yrs backend (Django, Postgres, AWS, K8s) | Senior Backend Engineer | 90 Strong |
| Ananya – senior backend on GCP | Senior Backend Engineer | 85 Strong (AWS gap, "has GCP") |
| Sneha – ML engineer, two-column PDF | Forward Deployed Engineer | 80 Strong |
| Rahul – data analyst | Data Analyst | 79 Strong |
| Vikram – solutions engineer | Senior Backend Engineer | 61 Partial |
| Kunal – keyword-stuffed | Senior Backend Engineer | 60, flagged "verify before screening" |
| Rohan – DevOps | Senior Backend Engineer | 48 Weak |
| Karthik – Java/Spring, no headings | Senior Backend Engineer | 37 Weak (has Azure/MySQL/Spring, shown as related skills) |
| Rahul – data analyst | Forward Deployed Engineer | 25 Weak |
| Faizan – frontend | Senior Backend Engineer | 13 Weak |
| Arjun – fresher | Senior Backend Engineer | 9 Weak (+ experience flag) |

---

## Known limitations

- **No OCR.** Scanned PDFs are detected and explained, not read. Adding Tesseract would fix it but makes "runs out of the box" harder, since it needs a system install.
- **Dictionary coverage.** About 100 tech skills. Soft skills and domain knowledge ("payments experience") aren't scored. The recruiter can add custom skills.
- **No semantics.** "Ran weekly calls with hospital IT teams" doesn't match "customer-facing". The tool shows it as a gap, and the screening question then asks about it, which I think is the right failure mode for a screening tool.
- **Experience years are approximate.** Bare years ("2019 – 2021") are assumed mid-year.

## What I'd build next

1. **Embeddings as a second opinion.** A small local sentence-transformer to catch semantic matches like the customer-facing example. It would be shown as "possible match – verify", never silently added to the score.
2. **Recruiter feedback loop.** Let the recruiter mark a skill as wrongly matched or missed, and use those corrections to grow the alias dictionary.
3. **Batch mode.** One JD, 50 resumes, a ranked table with the same per-skill breakdown and CSV export.
4. **OCR fallback** (Tesseract / PaddleOCR) for scanned resumes, with a visible "OCR'd text, check it" warning.
5. **ATS integration.** Push the 5-line summary straight into the candidate's profile instead of copy-paste.

---

## Project layout

```
app.py                     Streamlit UI (layout, inputs, tabs)
ui.py                      styles + HTML components (score meter, KPI tiles, skill lists); all
                           resume text is HTML-escaped before rendering
assets/                    logo + favicon
.streamlit/config.toml     theme (brand blue #0183FF, darker #0070E0 for text/buttons for contrast)
matcher/
  extract.py               PDF / DOCX / TXT -> text, edge-case handling, two-column detection
  sections.py              JD + resume section detection, name/title guesses, sanity checks
  skills.py                skill dictionary, aliases, implications, adjacent skills
  scoring.py               score + per-skill evidence table
  experience.py            years required vs years on resume
  questions.py             rule-based screening questions
  llm.py                   optional Groq rewrite + validation
  summary.py               5-line summary
scripts/make_realistic_resumes.py  formatted PDF/DOCX resumes (all people are fictional)
scripts/make_test_data.py  simple resumes + broken edge-case files
test_data/                 sample resumes (incl. broken files) and JDs
tests/                     pytest suite, incl. headless UI tests
```
