"""Turn uploaded files into plain text.

Nothing in here raises for bad input. Every path returns an ExtractResult so the
UI can tell the recruiter *why* a file didn't work (empty, scanned, locked, ...)
instead of showing a stack trace.
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass, field

import pdfplumber

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_PDF_PAGES = 10
MIN_USEFUL_CHARS = 150

SUPPORTED_EXTENSIONS = (".pdf", ".txt", ".docx")

# Characters PDFs love to emit that just get in the way of matching.
_CHAR_FIXES = {
    "ﬁ": "fi",
    "ﬂ": "fl",
    " ": " ",
    "​": "",
    "•": "-",
    "●": "-",
    "▪": "-",
    "": "-",
    "–": "-",
    "—": "-",
    "’": "'",
    "“": '"',
    "”": '"',
}


@dataclass
class ExtractResult:
    text: str = ""
    error: str | None = None
    warnings: list[str] = field(default_factory=list)
    pages: int = 0
    source: str = ""

    @property
    def ok(self) -> bool:
        return self.error is None and bool(self.text.strip())


def clean_text(raw: str) -> str:
    if not raw:
        return ""
    for bad, good in _CHAR_FIXES.items():
        raw = raw.replace(bad, good)
    # glyphs pdfminer can't map come out as "(cid:127)" - almost always bullet symbols
    raw = re.sub(r"\(cid:\d+\)", "-", raw)
    raw = raw.replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in raw.split("\n")]
    text = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def extract_text(filename: str, data: bytes) -> ExtractResult:
    """Entry point used by the app. Dispatches on extension."""
    name = (filename or "").lower()

    if data is None or len(data) == 0:
        return ExtractResult(error="The file is empty (0 bytes).", source=filename)
    if len(data) > MAX_FILE_BYTES:
        mb = len(data) / (1024 * 1024)
        return ExtractResult(
            error=f"The file is {mb:.1f} MB. Resumes over 5 MB are rejected - "
            "this is usually a scanned document or has embedded images.",
            source=filename,
        )

    if name.endswith(".pdf"):
        result = _from_pdf(data)
    elif name.endswith(".txt"):
        result = _from_txt(data)
    elif name.endswith(".docx"):
        result = _from_docx(data)
    else:
        return ExtractResult(
            error="Unsupported file type. Upload a PDF, DOCX or TXT resume.",
            source=filename,
        )

    result.source = filename
    if result.error is None:
        result.text = clean_text(result.text)
        if not result.text:
            result.error = result.error or "No readable text was found in the file."
        elif len(result.text) < MIN_USEFUL_CHARS:
            result.warnings.append(
                f"Only {len(result.text)} characters of text were extracted. "
                "The score below is unlikely to be meaningful."
            )
    return result


def _from_pdf(data: bytes) -> ExtractResult:
    # A renamed .docx or an HTML error page saved as .pdf is surprisingly common.
    if b"%PDF" not in data[:1024]:
        return ExtractResult(
            error="This file has a .pdf extension but isn't a PDF. "
            "It may be corrupted or a different format that was renamed."
        )

    result = ExtractResult()
    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            result.pages = len(pdf.pages)
            if result.pages == 0:
                result.error = "The PDF has no pages."
                return result

            pages = pdf.pages[:MAX_PDF_PAGES]
            if result.pages > MAX_PDF_PAGES:
                result.warnings.append(
                    f"PDF has {result.pages} pages; only the first {MAX_PDF_PAGES} were read."
                )

            chunks, image_pages, failed_pages, two_col = [], 0, [], 0
            for i, page in enumerate(pages, start=1):
                try:
                    text, split = _page_text(page)
                    chunks.append(text)
                    two_col += split
                    if page.images:
                        image_pages += 1
                except Exception:
                    failed_pages.append(i)

            if two_col:
                result.warnings.append(
                    "Two-column layout detected - columns were read separately. "
                    "Check 'What the parser read' if anything looks out of order."
                )

            if failed_pages:
                result.warnings.append(
                    f"Could not read page(s) {', '.join(map(str, failed_pages))}; they were skipped."
                )

            result.text = "\n".join(chunks)
            if len(result.text.strip()) < 20:
                if image_pages:
                    result.error = (
                        "This looks like a scanned / image-only PDF - there is no text layer "
                        "to read. Ask the candidate for a text-based PDF, or paste the resume "
                        "text in manually."
                    )
                else:
                    result.error = "The PDF opened fine but contains no text (blank pages?)."
    except Exception as exc:  # pdfminer raises a zoo of exception types
        msg = str(exc).lower()
        if "password" in msg or "encrypt" in msg or "Password" in type(exc).__name__:
            result.error = "The PDF is password-protected. Ask for an unlocked copy."
        else:
            result.error = (
                "The PDF could not be opened - it appears to be corrupted or truncated."
            )
    return result


def _find_gutter(words: list[dict], width: float, height: float) -> tuple[float, float] | None:
    """Look for an empty vertical strip that splits the page into two columns.

    Plain extract_text() reads straight across the page, so a sidebar resume
    comes out as "Python, SQL, PyTorch, that caught 40+ regressions" - skills
    glued onto experience bullets. If no word crosses some vertical line
    (ignoring a full-width header band at the top), we treat it as two columns.

    Returns (gutter_x, header_bottom) or None for a normal single-column page.
    """
    candidates = []
    for x in range(int(width * 0.2), int(width * 0.8), 2):
        crossing = [w for w in words if w["x0"] < x < w["x1"]]
        if len(crossing) > max(2, len(words) * 0.05):
            continue
        header_bottom = max((w["bottom"] for w in crossing), default=0.0)
        if header_bottom > height * 0.3:
            continue
        body = [w for w in words if w["top"] >= header_bottom]
        left = sum(w["x1"] <= x for w in body)
        if min(left, len(body) - left) < 0.15 * len(body):
            continue
        candidates.append((x, header_bottom))

    if not candidates:
        return None
    # take the middle of the widest run of clear x positions
    runs, run = [], [candidates[0]]
    for prev, cur in zip(candidates, candidates[1:]):
        if cur[0] - prev[0] == 2:
            run.append(cur)
        else:
            runs.append(run)
            run = [cur]
    runs.append(run)
    widest = max(runs, key=len)
    if len(widest) < 3:  # a gap narrower than ~6pt is just word spacing
        return None
    return widest[len(widest) // 2]


def _page_text(page) -> tuple[str, bool]:
    words = page.extract_words()
    if len(words) >= 40:
        split = _find_gutter(words, page.width, page.height)
        if split:
            x, top = split
            parts = []
            if top > 0:
                parts.append(page.crop((0, 0, page.width, top)).extract_text() or "")
            parts.append(page.crop((0, top, x, page.height)).extract_text() or "")
            parts.append(page.crop((x, top, page.width, page.height)).extract_text() or "")
            return "\n".join(parts), True
    return page.extract_text(x_tolerance=2, y_tolerance=3) or "", False


def _from_txt(data: bytes) -> ExtractResult:
    if b"\x00" in data[:2048]:
        return ExtractResult(error="This .txt file contains binary data and can't be read as text.")
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return ExtractResult(text=data.decode(encoding), pages=1)
        except UnicodeDecodeError:
            continue
    return ExtractResult(
        text=data.decode("latin-1", errors="replace"),
        pages=1,
        warnings=["Unusual text encoding - some characters may be garbled."],
    )


def _from_docx(data: bytes) -> ExtractResult:
    try:
        import docx  # python-docx; imported lazily so PDF-only setups still work
    except ImportError:
        return ExtractResult(error="DOCX support needs the python-docx package.")

    try:
        document = docx.Document(io.BytesIO(data))
    except Exception:
        return ExtractResult(error="The DOCX file could not be opened - it may be corrupted.")

    from docx.table import Table
    from docx.text.paragraph import Paragraph

    # Walk the body in document order. document.paragraphs + document.tables
    # would put every table at the end, which drops a mid-page skills table
    # into whatever section happens to come last.
    parts = []
    for child in document.element.body.iterchildren():
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            parts.append(Paragraph(child, document).text)
        elif tag == "tbl":
            for row in Table(child, document).rows:
                cells, seen = [], set()
                for cell in row.cells:
                    if id(cell._tc) in seen:  # merged cells repeat
                        continue
                    seen.add(id(cell._tc))
                    if cell.text.strip():
                        cells.append(cell.text.strip())
                parts.append(" | ".join(cells))
    return ExtractResult(text="\n".join(parts), pages=1)
