from pathlib import Path

import pytest

from matcher.extract import extract_text

RESUMES = Path(__file__).parent.parent / "test_data" / "resumes"


def _load(name):
    return extract_text(name, (RESUMES / name).read_bytes())


@pytest.mark.parametrize("name", [
    "priya_sharma_backend.pdf",
    "rahul_verma_data_analyst.pdf",
    "sneha_iyer_ml_two_column.pdf",
    "arjun_mehta_fresher.txt",
])
def test_good_resumes_parse(name):
    result = _load(name)
    assert result.ok, result.error
    assert len(result.text) > 300


@pytest.mark.parametrize("name, expected", [
    ("edge_empty_file.pdf", "empty"),
    ("edge_scanned_image_only.pdf", "scanned"),
    ("edge_password_protected.pdf", "password"),
    ("edge_corrupted_truncated.pdf", "corrupted"),
    ("edge_renamed_not_a_pdf.pdf", "isn't a PDF"),
    ("edge_blank_page.pdf", "no text"),
])
def test_bad_files_fail_gracefully(name, expected):
    result = _load(name)
    assert not result.ok
    assert expected.lower() in result.error.lower()


def test_two_column_pdf_is_read_column_by_column():
    result = _load("sneha_iyer_ml_two_column.pdf")
    text = result.text
    # with naive extraction the sidebar skills get glued onto experience bullets
    assert "PyTorch, that caught" not in text
    assert text.index("SKILLS") < text.index("EXPERIENCE")
    assert any("Two-column" in w for w in result.warnings)


def test_single_column_pdf_is_not_split():
    result = _load("priya_sharma_backend.pdf")
    assert not any("Two-column" in w for w in result.warnings)
    assert result.text.startswith("Priya Sharma")


def test_unsupported_extension():
    result = extract_text("resume.png", b"\x89PNG....")
    assert not result.ok
    assert "Unsupported" in result.error


def test_txt_with_windows_encoding():
    result = extract_text("r.txt", "Résumé of José - Python developer".encode("cp1252"))
    assert result.ok
    assert "José" in result.text


def test_binary_disguised_as_txt():
    result = extract_text("r.txt", b"\x00\x01\x02binary")
    assert not result.ok


def test_docx_including_tables():
    import io

    import docx

    doc = docx.Document()
    doc.add_paragraph("Meera Nair")
    doc.add_paragraph("EXPERIENCE")
    table = doc.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Skills"
    table.rows[0].cells[1].text = "Python, Kubernetes, Terraform"
    buf = io.BytesIO()
    doc.save(buf)

    result = extract_text("meera.docx", buf.getvalue())
    assert result.ok
    assert "Terraform" in result.text


def test_corrupted_docx():
    result = extract_text("x.docx", b"PK\x03\x04 not really a zip")
    assert not result.ok
    assert "corrupted" in result.error


def test_short_text_warns():
    result = extract_text("r.txt", b"Python developer")
    assert result.ok
    assert result.warnings
