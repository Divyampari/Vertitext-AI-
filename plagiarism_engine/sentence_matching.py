"""Sentence-level matching and lexical comparison module for VeriText AI.

Features:
- Exact sentence matching using normalized text comparisons.
- Sentence-level lexical similarity (word n-gram Jaccard and sub-linear term overlap).
- Match pair index mapping and candidate ranking.
- Categorization into transparent review levels: Exact, High, Moderate, Low, Unmatched.
"""

import re
from typing import List, Dict, Any, Tuple, Optional
from plagiarism_engine.preprocessing import tokenize_words


def compute_jaccard_similarity(tokens_a: List[str], tokens_b: List[str]) -> float:
    """Compute Jaccard similarity between two lists of tokens."""
    if not tokens_a or not tokens_b:
        return 0.0
    set_a = set(tokens_a)
    set_b = set(tokens_b)
    intersection = len(set_a.intersection(set_b))
    union = len(set_a.union(set_b))
    return round(intersection / union, 4) if union > 0 else 0.0


def compute_ngram_jaccard(tokens_a: List[str], tokens_b: List[str], n: int = 2) -> float:
    """Compute n-gram Jaccard overlap between token sequences."""
    if len(tokens_a) < n or len(tokens_b) < n:
        return compute_jaccard_similarity(tokens_a, tokens_b)

    ngrams_a = set(tuple(tokens_a[i:i+n]) for i in range(len(tokens_a) - n + 1))
    ngrams_b = set(tuple(tokens_b[i:i+n]) for i in range(len(tokens_b) - n + 1))

    intersection = len(ngrams_a.intersection(ngrams_b))
    union = len(ngrams_a.union(ngrams_b))
    return round(intersection / union, 4) if union > 0 else 0.0


def compute_sentence_lexical_similarity(sent_a_norm: str, sent_b_norm: str) -> float:
    """Calculate combined lexical similarity (unigram + bigram Jaccard) between two sentences."""
    tokens_a = tokenize_words(sent_a_norm, lowercase=True, remove_stopwords=False)
    tokens_b = tokenize_words(sent_b_norm, lowercase=True, remove_stopwords=False)

    if not tokens_a or not tokens_b:
        return 0.0

    # If normalized strings are strictly identical
    if sent_a_norm.strip() == sent_b_norm.strip() and sent_a_norm.strip():
        return 1.0

    unigram_sim = compute_jaccard_similarity(tokens_a, tokens_b)
    bigram_sim = compute_ngram_jaccard(tokens_a, tokens_b, n=2)

    # Blend: 50% unigram, 50% bigram
    blended = 0.5 * unigram_sim + 0.5 * bigram_sim
    return round(blended, 4)


def match_sentences_lexical(
    submitted_sentences: List[Dict[str, Any]],
    reference_docs: List[Dict[str, Any]],
    high_threshold: float = 0.65,
    mod_threshold: float = 0.35,
    low_threshold: float = 0.15
) -> List[Dict[str, Any]]:
    """Compare each submitted sentence against all candidate sentences across all reference documents.

    Returns structured comparison results for each submitted sentence.
    """
    results = []

    for sub_idx, sub_sent in enumerate(submitted_sentences):
        sub_norm = sub_sent.get("normalized_text", "")
        best_match: Optional[Dict[str, Any]] = None
        max_sim = 0.0
        is_exact = False

        for ref_doc in reference_docs:
            ref_title = ref_doc.get("title", "Untitled Reference")
            ref_id = ref_doc.get("id", None)
            ref_sents = ref_doc.get("sentences", [])

            for ref_idx, ref_sent in enumerate(ref_sents):
                ref_norm = ref_sent.get("normalized_text", "")

                # Exact match check
                if sub_norm and ref_norm and sub_norm == ref_norm:
                    is_exact = True
                    max_sim = 1.0
                    best_match = {
                        "ref_id": ref_id,
                        "ref_title": ref_title,
                        "ref_sent_index": ref_idx,
                        "ref_original_text": ref_sent.get("original_text", ""),
                        "ref_normalized_text": ref_norm,
                        "similarity": 1.0,
                        "match_type": "Exact match"
                    }
                    break

                # Lexical similarity
                sim = compute_sentence_lexical_similarity(sub_norm, ref_norm)
                if sim > max_sim:
                    max_sim = sim
                    best_match = {
                        "ref_id": ref_id,
                        "ref_title": ref_title,
                        "ref_sent_index": ref_idx,
                        "ref_original_text": ref_sent.get("original_text", ""),
                        "ref_normalized_text": ref_norm,
                        "similarity": sim,
                        "match_type": "High similarity" if sim >= high_threshold else (
                            "Moderate similarity" if sim >= mod_threshold else (
                                "Low similarity" if sim >= low_threshold else "Unmatched"
                            )
                        )
                    }

            if is_exact:
                break

        # Categorize
        if is_exact:
            category = "Exact match"
        elif max_sim >= high_threshold:
            category = "High similarity"
        elif max_sim >= mod_threshold:
            category = "Moderate similarity"
        elif max_sim >= low_threshold:
            category = "Low similarity"
        else:
            category = "Unmatched"

        results.append({
            "submitted_index": sub_idx,
            "submitted_original": sub_sent.get("original_text", ""),
            "submitted_normalized": sub_norm,
            "word_count": sub_sent.get("word_count", 0),
            "lexical_similarity": max_sim,
            "lexical_category": category,
            "best_ref_id": best_match["ref_id"] if best_match else None,
            "best_ref_title": best_match["ref_title"] if best_match else "None",
            "best_ref_sent_index": best_match["ref_sent_index"] if best_match else None,
            "best_ref_original": best_match["ref_original_text"] if best_match else "",
            "is_exact_match": is_exact
        })

    return results
