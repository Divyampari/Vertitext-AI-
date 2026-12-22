"""Unit tests for sentence-level exact matching, lexical similarity, and repeated sentences."""

import pytest
from plagiarism_engine.sentence_matching import (
    compute_jaccard_similarity,
    compute_ngram_jaccard,
    compute_sentence_lexical_similarity,
    match_sentences_lexical
)
from plagiarism_engine.preprocessing import segment_sentences


def test_jaccard_exact_and_disjoint():
    tokens_a = ["deep", "learning", "model", "accuracy"]
    tokens_b = ["deep", "learning", "model", "accuracy"]
    tokens_c = ["completely", "unrelated", "botanical", "plants"]

    assert compute_jaccard_similarity(tokens_a, tokens_b) == 1.0
    assert compute_jaccard_similarity(tokens_a, tokens_c) == 0.0


def test_minor_word_changes():
    # Only 1 word changed: "model" -> "architecture"
    sent_a = "deep neural network model for classification"
    sent_b = "deep neural network architecture for classification"

    sim = compute_sentence_lexical_similarity(sent_a, sent_b)
    # High lexical similarity expected (4 of 5 terms overlap -> ~0.57)
    assert sim >= 0.55
    assert sim < 1.0


def test_match_sentences_lexical_exact_and_partial():
    ref_text = (
        "Artificial intelligence has transformed modern computational research across numerous disciplines. "
        "Backpropagation computes the gradient of the loss function with respect to weights."
    )
    sub_text = (
        "Artificial intelligence has transformed modern computational research across numerous disciplines. "
        "Backpropagation determines the gradient of the loss metric with respect to weights. "
        "This is an entirely unique sentence that does not exist in any reference."
    )

    ref_doc = {
        "id": 1,
        "title": "Reference Paper",
        "sentences": segment_sentences(ref_text)
    }

    sub_sentences = segment_sentences(sub_text)
    matches = match_sentences_lexical(sub_sentences, [ref_doc])

    assert len(matches) == 3
    # First sentence is exact
    assert matches[0]["is_exact_match"] is True
    assert matches[0]["lexical_category"] == "Exact match"
    assert matches[0]["lexical_similarity"] == 1.0

    # Second sentence is partial match
    assert matches[1]["is_exact_match"] is False
    assert matches[1]["lexical_similarity"] > 0.40

    # Third sentence is unmatched
    assert matches[2]["lexical_category"] == "Unmatched"
    assert matches[2]["lexical_similarity"] < 0.15


def test_repeated_sentences():
    # Submission repeats the exact same sentence twice
    sub_text = "Natural language processing models have achieved state-of-the-art performance. Natural language processing models have achieved state-of-the-art performance."
    ref_text = "Natural language processing models have achieved state-of-the-art performance."

    ref_doc = {"id": 1, "title": "NLP Ref", "sentences": segment_sentences(ref_text)}
    sub_sents = segment_sentences(sub_text)
    matches = match_sentences_lexical(sub_sents, [ref_doc])

    assert len(matches) == 2
    assert matches[0]["is_exact_match"] is True
    assert matches[1]["is_exact_match"] is True
