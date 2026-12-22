"""Unit tests for the rule-based symbolic reasoning engine."""

import pytest
from plagiarism_engine.rules_engine import PlagiarismRulesEngine, DEFAULT_THRESHOLDS


def test_rule_01_exact_match():
    engine = PlagiarismRulesEngine()
    sub_sent = {"word_count": 12, "original_text": "Exact matching sentence."}
    lex_match = {
        "is_exact_match": True,
        "lexical_similarity": 1.0,
        "best_ref_title": "Paper A"
    }
    sem_match = {"semantic_similarity": 1.0, "is_available": True}
    cit_info = {"has_nearby_citation": False, "has_quote": False}

    flags = engine.evaluate_sentence_match(sub_sent, lex_match, sem_match, cit_info)
    assert any(f["rule_id"] == "RULE-01-EXACT" for f in flags)
    assert any(f["severity"] == "Critical" for f in flags)


def test_rule_02_paraphrase_risk():
    engine = PlagiarismRulesEngine()
    sub_sent = {"word_count": 14, "original_text": "Heavily paraphrased sentence with similar meaning."}
    # Low lexical (0.25) but high semantic (0.85)
    lex_match = {
        "is_exact_match": False,
        "lexical_similarity": 0.25,
        "best_ref_title": "Paper B"
    }
    sem_match = {"semantic_similarity": 0.85, "is_available": True}
    cit_info = {"has_nearby_citation": False, "has_quote": False}

    flags = engine.evaluate_sentence_match(sub_sent, lex_match, sem_match, cit_info)
    assert any(f["rule_id"] == "RULE-02-PARAPHRASE" for f in flags)
    assert any("Potential Paraphrase Risk" in f["rule_name"] for f in flags)


def test_rule_03_unattributed_similarity():
    engine = PlagiarismRulesEngine()
    sub_sent = {"word_count": 10, "original_text": "Highly similar sentence without attribution."}
    lex_match = {
        "is_exact_match": False,
        "lexical_similarity": 0.75,
        "best_ref_title": "Paper C"
    }
    sem_match = {"semantic_similarity": 0.80, "is_available": True}
    cit_info = {"has_nearby_citation": False, "has_quote": False}

    flags = engine.evaluate_sentence_match(sub_sent, lex_match, sem_match, cit_info)
    assert any(f["rule_id"] == "RULE-03-UNATTRIBUTED" for f in flags)


def test_rule_04_quoted_passage():
    engine = PlagiarismRulesEngine()
    sub_sent = {"word_count": 10, "original_text": 'As stated, "exact quoted text here".'}
    lex_match = {
        "is_exact_match": False,
        "lexical_similarity": 0.65,
        "best_ref_title": "Paper D"
    }
    sem_match = {"semantic_similarity": 0.70, "is_available": True}
    cit_info = {"has_nearby_citation": True, "has_quote": True, "nearby_citation_matches": ['"exact quoted text here"']}

    flags = engine.evaluate_sentence_match(sub_sent, lex_match, sem_match, cit_info)
    assert any(f["rule_id"] == "RULE-04-QUOTATION" for f in flags)


def test_rule_05_boilerplate_phrase():
    engine = PlagiarismRulesEngine()
    sub_sent = {"word_count": 4, "original_text": "In this paper we"}
    lex_match = {
        "is_exact_match": False,
        "lexical_similarity": 0.55,
        "best_ref_title": "Paper E"
    }
    sem_match = {"semantic_similarity": 0.40, "is_available": True}
    cit_info = {"has_nearby_citation": False, "has_quote": False}

    flags = engine.evaluate_sentence_match(sub_sent, lex_match, sem_match, cit_info)
    assert any(f["rule_id"] == "RULE-05-BOILERPLATE" for f in flags)
    assert any(f["severity"] == "Low" for f in flags)


def test_document_level_rules():
    engine = PlagiarismRulesEngine()

    # Zero references
    flags_no_ref = engine.evaluate_document_level(submitted_word_count=50, num_references=0, extraction_warnings=[])
    assert any(f["rule_id"] == "RULE-07-NO-REFS" for f in flags_no_ref)

    # Insufficient length
    flags_short = engine.evaluate_document_level(submitted_word_count=5, num_references=1, extraction_warnings=[])
    assert any(f["rule_id"] == "RULE-06-INSUFFICIENT-TEXT" for f in flags_short)

    # Extraction advisory
    flags_warn = engine.evaluate_document_level(
        submitted_word_count=50,
        num_references=1,
        extraction_warnings=["Scanned PDF detected."]
    )
    assert any(f["rule_id"] == "RULE-06-EXTRACTION-WARN" for f in flags_warn)
