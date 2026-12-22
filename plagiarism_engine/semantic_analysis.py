"""Semantic similarity and neural embedding module for VeriText AI.

Features:
- Lazy loading and memory caching of SentenceTransformer models.
- Graceful offline fallback when model cannot be downloaded or initialized.
- Cosine similarity computation across high-dimensional sentence embeddings.
- Candidate sentence matching with strict, uninflated similarity scoring.
"""

import os
from typing import List, Dict, Any, Optional, Tuple
import numpy as np

# Global model cache to avoid re-loading weights
_CACHED_MODEL = None
_MODEL_LOAD_FAILED = False
_MODEL_LOAD_ERROR_MSG = ""


def get_embedding_model(model_name: str = "all-MiniLM-L6-v2"):
    """Lazily load and cache the SentenceTransformer model.

    Returns (model, is_available, error_message).
    """
    global _CACHED_MODEL, _MODEL_LOAD_FAILED, _MODEL_LOAD_ERROR_MSG

    if _CACHED_MODEL is not None:
        return _CACHED_MODEL, True, ""

    if _MODEL_LOAD_FAILED:
        return None, False, _MODEL_LOAD_ERROR_MSG

    env_enabled = os.environ.get("VERITEXT_ENABLE_SEMANTIC_MODEL", "true").lower()
    if env_enabled in ["false", "0", "no"]:
        _MODEL_LOAD_FAILED = True
        _MODEL_LOAD_ERROR_MSG = "Semantic neural model is disabled via environment configuration."
        return None, False, _MODEL_LOAD_ERROR_MSG

    try:
        from sentence_transformers import SentenceTransformer
        # Initialize model
        model = SentenceTransformer(model_name)
        _CACHED_MODEL = model
        return model, True, ""
    except Exception as e:
        _MODEL_LOAD_FAILED = True
        _MODEL_LOAD_ERROR_MSG = (
            f"SentenceTransformer ('{model_name}') could not be loaded: {str(e)}. "
            "VeriText AI will operate in Lexical Fallback mode. Semantic embeddings are disabled."
        )
        return None, False, _MODEL_LOAD_ERROR_MSG


def is_semantic_available(model_name: str = "all-MiniLM-L6-v2") -> Tuple[bool, str]:
    """Check if semantic embedding model is ready without hard failure."""
    model, ok, msg = get_embedding_model(model_name)
    return ok, msg


def compute_sentence_embeddings(
    sentences: List[str],
    model_name: str = "all-MiniLM-L6-v2"
) -> Optional[np.ndarray]:
    """Compute dense embeddings for a list of sentences."""
    if not sentences:
        return np.empty((0, 384))

    model, ok, _ = get_embedding_model(model_name)
    if not ok or model is None:
        return None

    try:
        embeddings = model.encode(
            sentences,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=True
        )
        return embeddings
    except Exception:
        return None


def match_sentences_semantic(
    submitted_sentences: List[Dict[str, Any]],
    reference_docs: List[Dict[str, Any]],
    model_name: str = "all-MiniLM-L6-v2",
    similarity_threshold: float = 0.50
) -> Tuple[List[Dict[str, Any]], bool, str]:
    """Perform sentence-level semantic similarity matching using neural embeddings.

    Returns:
        (matches, is_semantic_enabled, status_message)
    """
    model, ok, msg = get_embedding_model(model_name)
    if not ok or model is None:
        # Fallback: return empty semantic details with clear status message
        fallback_results = []
        for s in submitted_sentences:
            fallback_results.append({
                "submitted_index": s.get("index", 0),
                "semantic_similarity": None,
                "semantic_category": "Disabled / Unavailable",
                "semantic_ref_id": None,
                "semantic_ref_title": None,
                "semantic_ref_sent_index": None,
                "semantic_ref_text": None,
                "is_available": False
            })
        return fallback_results, False, msg

    sub_texts = [s.get("normalized_text", "") for s in submitted_sentences]
    sub_embeds = compute_sentence_embeddings(sub_texts, model_name)
    if sub_embeds is None:
        return [], False, "Embedding computation failed."

    # Collect reference sentences and their pre-computed or on-the-fly embeddings
    flat_ref_entries = []
    flat_ref_texts = []

    for ref_doc in reference_docs:
        ref_id = ref_doc.get("id")
        ref_title = ref_doc.get("title", "Untitled Reference")
        for idx, ref_sent in enumerate(ref_doc.get("sentences", [])):
            text = ref_sent.get("normalized_text", "")
            if text:
                flat_ref_texts.append(text)
                flat_ref_entries.append({
                    "ref_id": ref_id,
                    "ref_title": ref_title,
                    "ref_sent_index": idx,
                    "ref_original_text": ref_sent.get("original_text", "")
                })

    if not flat_ref_texts:
        # No reference sentences available
        results = []
        for s in submitted_sentences:
            results.append({
                "submitted_index": s.get("index", 0),
                "semantic_similarity": 0.0,
                "semantic_category": "Unmatched",
                "semantic_ref_id": None,
                "semantic_ref_title": None,
                "semantic_ref_sent_index": None,
                "semantic_ref_text": None,
                "is_available": True
            })
        return results, True, "No reference candidate sentences available for comparison."

    ref_embeds = compute_sentence_embeddings(flat_ref_texts, model_name)
    if ref_embeds is None:
        return [], False, "Failed to compute reference embeddings."

    # Calculate cosine similarity matrix (dot product of normalized embeddings)
    # Shape: (num_submitted, num_references)
    sim_matrix = np.dot(sub_embeds, ref_embeds.T)

    results = []
    for sub_idx in range(len(submitted_sentences)):
        scores = sim_matrix[sub_idx]
        best_ref_idx = int(np.argmax(scores))
        best_score = round(float(scores[best_ref_idx]), 4)
        best_ref = flat_ref_entries[best_ref_idx]

        if best_score >= 0.85:
            cat = "Very High Semantic Similarity"
        elif best_score >= 0.70:
            cat = "High Semantic Similarity"
        elif best_score >= 0.50:
            cat = "Moderate Semantic Similarity"
        elif best_score >= 0.30:
            cat = "Low Semantic Similarity"
        else:
            cat = "Unmatched"

        results.append({
            "submitted_index": sub_idx,
            "semantic_similarity": best_score,
            "semantic_category": cat,
            "semantic_ref_id": best_ref["ref_id"],
            "semantic_ref_title": best_ref["ref_title"],
            "semantic_ref_sent_index": best_ref["ref_sent_index"],
            "semantic_ref_text": best_ref["ref_original_text"],
            "is_available": True
        })

    return results, True, "Semantic neural similarity completed successfully."
