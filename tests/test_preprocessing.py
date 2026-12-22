"""Unit tests for text preprocessing, sentence segmentation, and normalization."""

import pytest
from plagiarism_engine.preprocessing import (
    normalize_unicode,
    segment_sentences,
    tokenize_words,
    validate_text,
    CRITICAL_NEGATIONS
)


def test_normalize_unicode_smart_quotes_and_dashes():
    raw = "“Artificial Intelligence” is a ‘game-changer’—indeed\u00a0true."
    norm = normalize_unicode(raw)
    assert '"Artificial Intelligence"' in norm
    assert "'game-changer'" in norm
    assert " -- " in norm
    assert "\u00a0" not in norm


def test_segment_sentences_with_abbreviations():
    text = "Dr. Smith et al. presented the results in Fig. 2. The algorithm converged quickly. However, e.g. edge cases remained."
    sentences = segment_sentences(text)
    # Shouldn't break on Dr. or et al. or Fig. 2.
    assert len(sentences) >= 2
    assert "Dr. Smith et al." in sentences[0]["original_text"]
    assert "converged quickly" in sentences[1]["original_text"]


def test_segment_sentences_empty_and_whitespace():
    assert segment_sentences("") == []
    assert segment_sentences("   \n\t  ") == []


def test_tokenize_preserves_negations():
    text = "The model did not overfit and will never diverge."
    tokens = tokenize_words(text, lowercase=True, remove_stopwords=True)
    assert "not" in tokens
    assert "never" in tokens
    # Verify critical negation constants
    for neg in ["not", "never", "neither", "no"]:
        assert neg in CRITICAL_NEGATIONS


def test_validate_text_scenarios():
    # Empty text
    valid, msg = validate_text("")
    assert not valid
    assert "empty" in msg.lower()

    # Very short text (< 3 words)
    valid, msg = validate_text("Hello there")
    assert not valid
    assert "minimum" in msg.lower()

    # Valid text
    valid, msg = validate_text("This is an acceptable academic sentence with multiple words.")
    assert valid


def test_unicode_and_punctuation_handling():
    text = "Müller & Söhne investigated naïve Bayes; cost: €500 / $600."
    norm = normalize_unicode(text)
    assert "Müller" in norm
    assert "naïve" in norm
    tokens = tokenize_words(norm)
    assert "müller" in tokens or "muller" in tokens
