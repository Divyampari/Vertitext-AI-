"""Document-level similarity analysis module for VeriText AI.

Features:
- TF-IDF vectorization with configurable n-gram ranges (unigrams & bigrams).
- Cosine similarity between submitted document and reference documents.
- Shared vocabulary and keyword overlap analysis.
- Clear explanatory documentation separating lexical similarity from plagiarism verdict.
"""

from typing import List, Dict, Any, Tuple
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def compute_document_tfidf_similarity(
    submitted_text: str,
    reference_texts: List[str],
    ngram_range: Tuple[int, int] = (1, 2),
    min_df: int = 1
) -> Tuple[List[float], List[str]]:
    """Compute cosine similarity between submitted document and reference documents using TF-IDF."""
    if not submitted_text.strip() or not reference_texts:
        return [0.0] * len(reference_texts), []

    all_docs = [submitted_text] + reference_texts
    try:
        vectorizer = TfidfVectorizer(
            ngram_range=ngram_range,
            min_df=min_df,
            token_pattern=r"(?u)\b[a-zA-Z0-9_-]+\b",
            sublinear_tf=True
        )
        tfidf_matrix = vectorizer.fit_transform(all_docs)
        sim_scores = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:]).flatten()
        feature_names = vectorizer.get_feature_names_out()

        # Identify shared terms with highest weight in submitted document
        sub_vector = tfidf_matrix[0].toarray().flatten()
        top_indices = sub_vector.argsort()[::-1][:20]
        top_terms = [feature_names[i] for i in top_indices if sub_vector[i] > 0]

        return [round(float(s), 4) for s in sim_scores], top_terms
    except Exception:
        # Fallback if vocabulary is completely empty or exception occurs
        return [0.0] * len(reference_texts), []


def analyze_document_similarity(
    submitted_title: str,
    submitted_text: str,
    references: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """Execute complete document-level similarity evaluation."""
    if not references:
        return {
            "submitted_title": submitted_title,
            "overall_lexical_similarity": 0.0,
            "max_reference_similarity": 0.0,
            "most_similar_reference": None,
            "reference_comparisons": [],
            "shared_keywords": [],
            "explanation": "No reference documents were provided for comparison."
        }

    ref_texts = [r.get("text", "") for r in references]
    ref_titles = [r.get("title", f"Reference {i+1}") for i, r in enumerate(references)]

    sim_scores, top_terms = compute_document_tfidf_similarity(submitted_text, ref_texts)

    comparisons = []
    max_score = 0.0
    most_similar_ref = None

    for idx, (ref, score) in enumerate(zip(references, sim_scores)):
        title = ref.get("title", f"Reference {idx+1}")
        ref_id = ref.get("id")
        comp = {
            "ref_id": ref_id,
            "title": title,
            "lexical_similarity": score,
            "similarity_percentage": round(score * 100, 2),
            "word_count": len(ref.get("text", "").split())
        }
        comparisons.append(comp)
        if score > max_score:
            max_score = score
            most_similar_ref = title

    # Average and maximum lexical similarity
    avg_score = round(float(np.mean(sim_scores)), 4) if sim_scores else 0.0

    return {
        "submitted_title": submitted_title,
        "overall_lexical_similarity": max_score,
        "average_lexical_similarity": avg_score,
        "max_reference_similarity": max_score,
        "most_similar_reference": most_similar_ref,
        "reference_comparisons": comparisons,
        "shared_keywords": top_terms[:10],
        "explanation": (
            f"The submitted text shares a peak lexical TF-IDF similarity of {max_score*100:.1f}% "
            f"with reference '{most_similar_ref or 'None'}'. Lexical similarity measures exact and "
            "n-gram vocabulary overlap, but may not reflect paraphrased passages with synonymous wording."
        )
    }
