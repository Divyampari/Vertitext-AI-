"""Unit tests for citation detection (Author-Year, Bracketed [n]) and quotation proximity."""

import pytest
from plagiarism_engine.citation_analysis import (
    detect_citations_in_sentence,
    analyze_citation_context
)
from plagiarism_engine.preprocessing import segment_sentences


def test_detect_author_year_parenthetical():
    sent = "Recent transformer breakthroughs have achieved remarkable accuracy (Vaswani et al., 2017)."
    res = detect_citations_in_sentence(sent)
    assert res["has_citation"] is True
    assert "Author-Year (Parenthetical)" in res["citation_types"]
    assert any("Vaswani et al., 2017" in c for c in res["citation_matches"])


def test_detect_author_year_narrative():
    sent = "According to LeCun (2015), deep convolutional networks are biologically inspired."
    res = detect_citations_in_sentence(sent)
    assert res["has_citation"] is True
    assert "Author-Year (Narrative)" in res["citation_types"]


def test_detect_bracketed_numbered_citation():
    sent = "Several optimization algorithms have been proposed to accelerate convergence [1, 2]."
    res = detect_citations_in_sentence(sent)
    assert res["has_citation"] is True
    assert "Numbered / Bracketed [n]" in res["citation_types"]


def test_detect_quotes():
    sent = 'The author stated, "academic integrity is fundamental to scientific inquiry" before continuing.'
    res = detect_citations_in_sentence(sent)
    assert res["has_quote"] is True
    assert len(res["quote_matches"]) > 0


def test_citation_proximity_context():
    text = (
        "In this study we examine neural network convergence. "
        "Deep learning architectures extract features from training data (Goodfellow et al., 2016). "
        "Therefore, our experimental results validate this hypothesis."
    )
    sents = segment_sentences(text)
    # Proximity window = 1 means sentence 0 and 2 should detect nearby citation in sentence 1
    results = analyze_citation_context(sents, proximity_window=1)
    assert len(results) == 3
    # Sentence 0 does not have direct citation, but has nearby citation
    assert results[0]["has_direct_citation"] is False
    assert results[0]["has_nearby_citation"] is True

    # Sentence 1 has direct citation
    assert results[1]["has_direct_citation"] is True
    assert results[1]["has_nearby_citation"] is True

    # Sentence 2 has nearby citation
    assert results[2]["has_direct_citation"] is False
    assert results[2]["has_nearby_citation"] is True


def test_extract_reference_section_and_entries():
    from plagiarism_engine.citation_analysis import (
        extract_reference_section,
        parse_reference_entries,
        perform_citation_and_reference_review,
    )
    doc = (
        "Recent advances in natural language processing rely on self-attention [1]. "
        "Furthermore, Smith (2020) demonstrated improvements in semantic coherence.\n\n"
        "References\n"
        "[1] Vaswani, A. et al. (2017). Attention is all you need. NeurIPS.\n"
        "[2] Smith, J. (2020). Semantic Coherence in Transformers.\n"
        "[3] Doe, J. Incomplete reference entry with no date or publisher."
    )
    ref_sec = extract_reference_section(doc)
    assert ref_sec["has_reference_section"] is True
    assert "References" in ref_sec["header_found"]
    
    entries = parse_reference_entries(ref_sec["references_text"])
    assert len(entries) == 3
    assert entries[0]["year"] == "2017"
    assert entries[2]["is_incomplete"] is True

    review = perform_citation_and_reference_review(doc)
    assert review["has_reference_section"] is True
    assert review["total_reference_entries"] == 3
    assert len(review["incomplete_references"]) >= 1
    assert "IEEE" in review["detected_style"] or "Mixed" in review["detected_style"]
