"""Unit tests for document-level TF-IDF similarity and keyword overlap."""

import pytest
from plagiarism_engine.document_similarity import (
    compute_document_tfidf_similarity,
    analyze_document_similarity
)


def test_identical_documents_high_similarity():
    text = (
        "Deep learning models rely upon multi-layered artificial neural networks "
        "to automatically extract hierarchical representations from high-dimensional datasets. "
        "Backpropagation computes the gradient of the loss function with respect to weights."
    )
    scores, top_terms = compute_document_tfidf_similarity(text, [text])
    assert len(scores) == 1
    # Cosine similarity of identical documents must be approx 1.0
    assert scores[0] >= 0.98
    assert len(top_terms) > 0


def test_completely_unrelated_documents():
    text_ai = (
        "Deep learning models rely upon multi-layered artificial neural networks "
        "to automatically extract hierarchical representations from datasets."
    )
    text_botany = (
        "Photosynthesis enables green plants to synthesize organic glucose from atmospheric "
        "carbon dioxide and moisture utilizing sunlight."
    )
    scores, _ = compute_document_tfidf_similarity(text_ai, [text_botany])
    assert len(scores) == 1
    # Overlap between neural networks and photosynthesis should be virtually zero
    assert scores[0] < 0.10


def test_analyze_document_similarity_multiple_references():
    submitted = "Deep neural networks learn representations from data via backpropagation."
    ref1 = {"id": 1, "title": "AI Paper", "text": "Deep neural networks learn representations from data."}
    ref2 = {"id": 2, "title": "Botany Paper", "text": "Photosynthesis converts solar light into glucose."}

    res = analyze_document_similarity("My Assignment", submitted, [ref1, ref2])
    assert res["submitted_title"] == "My Assignment"
    assert res["most_similar_reference"] == "AI Paper"
    assert res["max_reference_similarity"] > 0.50
    assert len(res["reference_comparisons"]) == 2
    assert res["reference_comparisons"][0]["similarity_percentage"] > res["reference_comparisons"][1]["similarity_percentage"]


def test_zero_references_baseline():
    res = analyze_document_similarity("Empty Test", "Some submitted text here.", [])
    assert res["overall_lexical_similarity"] == 0.0
    assert res["most_similar_reference"] is None
    assert "No reference documents were provided" in res["explanation"]
