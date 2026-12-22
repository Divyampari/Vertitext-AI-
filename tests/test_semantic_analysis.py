"""Unit tests for semantic analysis, graceful offline fallback, and uninflated cosine scores."""

import os
from unittest.mock import patch, MagicMock
import numpy as np
import pytest
from plagiarism_engine.semantic_analysis import (
    match_sentences_semantic,
    compute_sentence_embeddings,
    get_embedding_model
)


def test_semantic_fallback_when_disabled():
    with patch.dict(os.environ, {"VERITEXT_ENABLE_SEMANTIC_MODEL": "false"}):
        # Force re-check
        from plagiarism_engine import semantic_analysis
        semantic_analysis._CACHED_MODEL = None
        semantic_analysis._MODEL_LOAD_FAILED = False

        sub_sents = [{"index": 0, "normalized_text": "Sample sentence."}]
        ref_docs = [{"id": 1, "title": "Ref", "sentences": [{"normalized_text": "Sample sentence."}]}]

        results, enabled, msg = match_sentences_semantic(sub_sents, ref_docs)
        assert enabled is False
        assert len(results) == 1
        assert results[0]["is_available"] is False
        assert results[0]["semantic_similarity"] is None


def test_semantic_matching_with_mocked_model():
    # Mock SentenceTransformer to run deterministic, fast, offline tests
    mock_model = MagicMock()

    # Define mock encode: normalized 2D vectors
    def mock_encode(sentences, **kwargs):
        arr = []
        for s in sentences:
            if "neural" in s:
                arr.append([1.0, 0.0, 0.0])
            elif "plant" in s:
                arr.append([0.0, 1.0, 0.0])
            else:
                arr.append([0.0, 0.0, 1.0])
        return np.array(arr, dtype=np.float32)

    mock_model.encode.side_effect = mock_encode

    with patch("plagiarism_engine.semantic_analysis.get_embedding_model", return_value=(mock_model, True, "")):
        sub_sents = [
            {"index": 0, "normalized_text": "deep neural systems", "original_text": "deep neural systems"},
            {"index": 1, "normalized_text": "green plant growth", "original_text": "green plant growth"}
        ]
        ref_docs = [
            {
                "id": 1,
                "title": "AI Ref",
                "sentences": [
                    {"normalized_text": "artificial neural networks", "original_text": "artificial neural networks"}
                ]
            }
        ]

        results, enabled, msg = match_sentences_semantic(sub_sents, ref_docs)
        assert enabled is True
        assert len(results) == 2

        # Sentence 0 (neural vs neural) should have dot product 1.0
        assert results[0]["semantic_similarity"] == 1.0
        assert results[0]["semantic_ref_title"] == "AI Ref"

        # Sentence 1 (plant vs neural) should have dot product 0.0 — no artificial inflation
        assert results[1]["semantic_similarity"] == 0.0
        assert results[1]["semantic_category"] == "Unmatched"
