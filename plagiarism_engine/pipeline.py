"""End-to-end analysis pipeline orchestrator for VeriText AI.

Connects preprocessing, document-level similarity, sentence-level lexical matching,
neural semantic analysis, citation heuristics, and the symbolic rule engine.
"""

from datetime import datetime
from typing import List, Dict, Any, Optional

from plagiarism_engine.preprocessing import segment_sentences, normalize_unicode
from plagiarism_engine.file_extraction import compute_sha256
from plagiarism_engine.document_similarity import analyze_document_similarity
from plagiarism_engine.sentence_matching import match_sentences_lexical
from plagiarism_engine.semantic_analysis import match_sentences_semantic, is_semantic_available
from plagiarism_engine.citation_analysis import analyze_citation_context
from plagiarism_engine.rules_engine import PlagiarismRulesEngine
from plagiarism_engine.review_assistant import generate_review_guidance


def run_plagiarism_analysis(
    submitted_title: str,
    submitted_text: str,
    references: List[Dict[str, Any]],
    enable_semantic: bool = True,
    thresholds: Optional[Dict[str, Any]] = None,
    extraction_warnings: Optional[List[str]] = None,
    enable_online_search: bool = False,
    enable_pdf_search: bool = False,
) -> Dict[str, Any]:
    """Execute complete multi-layered academic similarity analysis."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    sub_sha256 = compute_sha256(submitted_text.encode("utf-8")) if submitted_text else ""
    ext_warnings = extraction_warnings or []

    # 1. Segment submitted document
    sub_sentences = segment_sentences(submitted_text)
    total_words = sum(s.get("word_count", 0) for s in sub_sentences)
    total_sentences = len(sub_sentences)

    # 2. Segment each reference document
    prepared_references = []
    for ref in references:
        ref_text = ref.get("text", "")
        r_sentences = segment_sentences(ref_text)
        prepared_references.append({
            "id": ref.get("id"),
            "title": ref.get("title", "Untitled Reference"),
            "text": ref_text,
            "sentences": r_sentences,
            "word_count": sum(rs.get("word_count", 0) for rs in r_sentences)
        })

    # 3. Document-Level Lexical Similarity (TF-IDF)
    doc_sim_result = analyze_document_similarity(
        submitted_title=submitted_title,
        submitted_text=submitted_text,
        references=prepared_references
    )

    # 4. Sentence-Level Lexical Matching
    lexical_matches = match_sentences_lexical(
        submitted_sentences=sub_sentences,
        reference_docs=prepared_references
    )

    # 5. Semantic Sentence Matching (Neural Embeddings)
    semantic_matches = []
    semantic_enabled_actual = False
    semantic_msg = "Semantic analysis disabled by user request."

    if enable_semantic and prepared_references:
        sem_matches, sem_enabled, sem_msg = match_sentences_semantic(
            submitted_sentences=sub_sentences,
            reference_docs=prepared_references
        )
        semantic_matches = sem_matches
        semantic_enabled_actual = sem_enabled
        semantic_msg = sem_msg
    else:
        # Default empty semantic matches
        for s in sub_sentences:
            semantic_matches.append({
                "submitted_index": s.get("index", 0),
                "semantic_similarity": None,
                "semantic_category": "Disabled",
                "semantic_ref_id": None,
                "semantic_ref_title": None,
                "semantic_ref_sent_index": None,
                "semantic_ref_text": None,
                "is_available": False
            })

    # 6. Citation & Attribution Context Analysis
    citation_results = analyze_citation_context(sub_sentences)

    # 7. Symbolic Rule-Based Reasoning Engine Evaluation
    rules_engine = PlagiarismRulesEngine(thresholds=thresholds)
    doc_level_flags = rules_engine.evaluate_document_level(
        submitted_word_count=total_words,
        num_references=len(prepared_references),
        extraction_warnings=ext_warnings
    )

    # Combine sentence-level findings
    combined_sentences = []
    exact_count = 0
    high_count = 0
    mod_count = 0
    low_count = 0
    unmatched_count = 0
    paraphrase_count = 0
    citation_concern_count = 0

    for i in range(total_sentences):
        sub_s = sub_sentences[i]
        lex_m = lexical_matches[i] if i < len(lexical_matches) else {}
        sem_m = semantic_matches[i] if i < len(semantic_matches) else {}
        cit_info = citation_results[i] if i < len(citation_results) else {}

        # Evaluate rules for this sentence
        sentence_flags = rules_engine.evaluate_sentence_match(
            sub_sent=sub_s,
            lexical_match=lex_m,
            semantic_match=sem_m,
            citation_info=cit_info
        )

        is_exact = lex_m.get("is_exact_match", False)
        lex_sim = lex_m.get("lexical_similarity", 0.0)
        sem_sim = sem_m.get("semantic_similarity")
        sem_avail = sem_m.get("is_available", False)

        # Primary classification assignment
        if is_exact:
            classification = "Exact match"
            exact_count += 1
        elif any(f.get("rule_id") == "RULE-02-PARAPHRASE" for f in sentence_flags):
            classification = "Possible paraphrase"
            paraphrase_count += 1
        elif lex_sim >= 0.65 or (sem_avail and sem_sim is not None and sem_sim >= 0.80):
            classification = "High similarity"
            high_count += 1
        elif lex_sim >= 0.35 or (sem_avail and sem_sim is not None and sem_sim >= 0.60):
            classification = "Moderate similarity"
            mod_count += 1
        elif lex_sim >= 0.15 or (sem_avail and sem_sim is not None and sem_sim >= 0.40):
            classification = "Low similarity"
            low_count += 1
        else:
            classification = "Unmatched"
            unmatched_count += 1

        if any(f.get("rule_id") == "RULE-03-UNATTRIBUTED" for f in sentence_flags):
            citation_concern_count += 1

        best_ref_title = lex_m.get("best_ref_title")
        if (not best_ref_title or best_ref_title == "None") and sem_m.get("semantic_ref_title"):
            best_ref_title = sem_m.get("semantic_ref_title")

        best_ref_text = lex_m.get("best_ref_original")
        if (not best_ref_text or not best_ref_text.strip()) and sem_m.get("semantic_ref_text"):
            best_ref_text = sem_m.get("semantic_ref_text")

        combined_sentences.append({
            "submitted_index": i,
            "submitted_original": sub_s.get("original_text", ""),
            "submitted_normalized": sub_s.get("normalized_text", ""),
            "word_count": sub_s.get("word_count", 0),
            "lexical_similarity": lex_sim,
            "semantic_similarity": sem_sim,
            "classification": classification,
            "best_ref_id": lex_m.get("best_ref_id") or sem_m.get("semantic_ref_id"),
            "best_ref_title": best_ref_title,
            "best_ref_original": best_ref_text,
            "has_nearby_citation": cit_info.get("has_nearby_citation", False),
            "has_quote": cit_info.get("has_quote", False),
            "citation_matches": cit_info.get("citation_matches", []),
            "citation_types": cit_info.get("citation_types", []),
            "flags": sentence_flags,
            "resolution": "Unresolved"
        })

    summary = {
        "submitted_title": submitted_title,
        "submitted_sha256": sub_sha256,
        "timestamp": timestamp,
        "total_words": total_words,
        "total_sentences": total_sentences,
        "reference_count": len(prepared_references),
        "overall_lexical_similarity": doc_sim_result.get("overall_lexical_similarity", 0.0),
        "exact_matches": exact_count,
        "high_similarity_matches": high_count,
        "moderate_similarity_matches": mod_count,
        "low_similarity_matches": low_count,
        "unmatched_sentences": unmatched_count,
        "paraphrase_risks": paraphrase_count,
        "citation_concerns": citation_concern_count,
        "semantic_model_status": {
            "enabled": semantic_enabled_actual,
            "message": semantic_msg
        },
        "document_flags": doc_level_flags
    }

    # 8. Optional Online Source Matching & PDF Candidate Search
    online_results = {
        "is_configured": False,
        "api_key_present": False,
        "queries_run": [],
        "web_matches": [],
        "pdf_candidates": [],
        "summary": {
            "total_sources_found": 0,
            "verified_matches_count": 0,
            "candidate_sources_count": 0,
            "highest_online_similarity": 0.0,
        },
        "status_message": "Online search was not enabled for this analysis.",
    }

    if enable_online_search:
        from plagiarism_engine.online_search import perform_online_source_search
        try:
            online_results = perform_online_source_search(
                text=submitted_text,
                max_queries=3,
                verify_pages=True,
                include_pdf_search=enable_pdf_search,
            )
        except Exception as e:
            online_results["status_message"] = f"Online search failed: {str(e)}"

    summary["online_sources_found"] = online_results.get("summary", {}).get("total_sources_found", 0)
    summary["online_highest_similarity"] = online_results.get("summary", {}).get("highest_online_similarity", 0.0)

    full_report = {
        "summary": summary,
        "doc_similarity": doc_sim_result,
        "sentence_matches": combined_sentences,
        "online_results": online_results,
        "review_guidance": {}
    }

    # Generate grounded AI Review Assistant recommendations
    review_guidance = generate_review_guidance(full_report)
    full_report["review_guidance"] = review_guidance

    return full_report
