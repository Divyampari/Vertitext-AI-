"""Unit tests for plagiarism_engine.document_review module."""

import pytest
from plagiarism_engine.document_review import (
    analyze_document_issues,
    generate_highlighted_document_html,
    apply_issue_correction,
    compute_document_diff,
    export_document_as_txt,
    export_document_as_docx,
    export_document_as_pdf,
    CATEGORY_COLORS,
)


@pytest.fixture
def sample_text_with_issues():
    return (
        "Artificial intelligence has transformed computational reserach across disciplines.\n\n"
        "It is evident that the the algorithms can accomodate large datasets,and optimize parameters. "
        "He have developed novel neural frameworks for this analysis.\n\n"
        "Studies have shown that deep neural models outperform classical baselines.\n\n"
        "Artificial intelligence has transformed computational reserach across disciplines.\n\n"
        "This is an extremely extended run-on sentence that continues across multiple clauses without pausing "
        "or providing appropriate semicolons or logical connectors to separate the independent empirical propositions "
        "and hence substantially exceeds normal readability parameters."
    )


def test_analyze_document_issues_detects_categories(sample_text_with_issues):
    result = analyze_document_issues(sample_text_with_issues)
    assert result["total_issues"] > 0
    counts = result["counts"]

    # Check spelling detection ("reserach", "accomodate")
    assert counts.get("spelling", 0) >= 1
    # Check grammar ("the the", "He have")
    assert counts.get("grammar", 0) >= 1
    # Check punctuation (missing space after comma in "datasets,and")
    assert counts.get("punctuation", 0) >= 1
    # Check repeated sentence
    assert counts.get("repetition", 0) >= 1
    # Check missing citation ("Studies have shown that")
    assert counts.get("citation", 0) >= 1
    # Check clarity (run-on sentence > 38 words)
    assert counts.get("clarity", 0) >= 1


def test_analyze_empty_document():
    res = analyze_document_issues("")
    assert res["total_issues"] == 0
    assert res["statistics"]["word_count"] == 0


def test_generate_highlighted_document_html(sample_text_with_issues):
    analysis = analyze_document_issues(sample_text_with_issues)
    html = generate_highlighted_document_html(sample_text_with_issues, analysis["issues"])
    assert "<mark id=" in html
    assert "vt-document-viewer" in html


def test_apply_issue_correction():
    original = "This is a seperate item."
    res = analyze_document_issues(original)
    spelling_issues = [i for i in res["issues"] if i["category"] == "spelling"]
    assert len(spelling_issues) == 1
    corrected = apply_issue_correction(original, spelling_issues[0], "separate")
    assert corrected == "This is a separate item."


def test_compute_document_diff():
    orig = "The quick brown fox jumps over the lazy dog."
    edited = "The quick brown fox leaps over the energetic dog."
    diff = compute_document_diff(orig, edited)
    assert diff["original_word_count"] == 9
    assert diff["edited_word_count"] == 9
    assert "+ " in diff["diff_html"] or "- " in diff["diff_html"]


def test_export_document_as_txt():
    text = "Sample reviewed text content."
    b = export_document_as_txt(text)
    assert isinstance(b, bytes)
    assert b.decode("utf-8") == text


def test_export_document_as_docx():
    text = "# Introduction\n\nThis is paragraph one.\n\n* Bullet item"
    b = export_document_as_docx(text, title="Test Doc")
    assert isinstance(b, bytes)
    assert len(b) > 500  # valid docx file size


def test_export_document_as_pdf():
    text = "# Title\n\nThis is a sample document for PDF generation testing."
    b = export_document_as_pdf(text, title="Test PDF")
    assert isinstance(b, bytes)
    assert b.startswith(b"%PDF")
