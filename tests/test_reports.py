"""Unit tests for DataFrame generation, CSV, JSON, and HTML report exports."""

import json
import pytest
from plagiarism_engine.report_generator import (
    generate_matches_dataframe,
    export_report_csv,
    export_report_json,
    export_report_html
)


@pytest.fixture
def sample_report():
    return {
        "summary": {
            "submitted_title": "AI Thesis Draft",
            "submitted_sha256": "abcdef1234567890",
            "timestamp": "2026-10-23 21:00:00",
            "total_words": 120,
            "total_sentences": 2,
            "reference_count": 1,
            "overall_lexical_similarity": 0.85,
            "exact_matches": 1,
            "high_similarity_matches": 0,
            "moderate_similarity_matches": 0,
            "low_similarity_matches": 0,
            "unmatched_sentences": 1,
            "paraphrase_risks": 0,
            "citation_concerns": 0,
            "semantic_model_status": {"enabled": True, "message": "OK"}
        },
        "sentence_matches": [
            {
                "submitted_index": 0,
                "submitted_original": "Artificial intelligence has transformed modern computational research across numerous disciplines.",
                "submitted_normalized": "artificial intelligence has transformed modern computational research across numerous disciplines",
                "word_count": 10,
                "lexical_similarity": 1.0,
                "semantic_similarity": 1.0,
                "classification": "Exact match",
                "best_ref_id": 1,
                "best_ref_title": "AI Foundation Paper",
                "best_ref_original": "Artificial intelligence has transformed modern computational research across numerous disciplines.",
                "has_nearby_citation": False,
                "has_quote": False,
                "flags": [
                    {
                        "rule_id": "RULE-01-EXACT",
                        "rule_name": "Verbatim Exact Overlap",
                        "severity": "Critical",
                        "suggested_action": "Inspect primary source."
                    }
                ],
                "resolution": "Unresolved"
            },
            {
                "submitted_index": 1,
                "submitted_original": "In this thesis we present an original comparative benchmark.",
                "submitted_normalized": "in this thesis we present an original comparative benchmark",
                "word_count": 9,
                "lexical_similarity": 0.05,
                "semantic_similarity": 0.12,
                "classification": "Unmatched",
                "best_ref_id": None,
                "best_ref_title": "None",
                "best_ref_original": "",
                "has_nearby_citation": False,
                "has_quote": False,
                "flags": [],
                "resolution": "Clear"
            }
        ]
    }


def test_generate_matches_dataframe(sample_report):
    df = generate_matches_dataframe(sample_report)
    assert len(df) == 2
    assert "Sentence #" in df.columns
    assert "Submitted Passage" in df.columns
    assert "Lexical Sim (%)" in df.columns
    assert "Classification" in df.columns
    assert df.iloc[0]["Classification"] == "Exact match"
    assert df.iloc[1]["Classification"] == "Unmatched"


def test_export_report_csv(sample_report):
    df = generate_matches_dataframe(sample_report)
    csv_str = export_report_csv(df)
    assert "Sentence #,Submitted Passage,Lexical Sim (%),Semantic Sim (%)" in csv_str
    assert "Artificial intelligence has transformed" in csv_str


def test_export_report_json(sample_report):
    json_str = export_report_json(sample_report)
    parsed = json.loads(json_str)
    assert parsed["summary"]["submitted_title"] == "AI Thesis Draft"
    assert len(parsed["sentence_matches"]) == 2


def test_export_report_html(sample_report):
    html_str = export_report_html(sample_report)
    assert "<!DOCTYPE html>" in html_str
    assert "VeriText AI" in html_str
    assert "AI Thesis Draft" in html_str
    assert "badge-exact" in html_str
    assert "Verbatim Exact Overlap" in html_str
    assert "Academic Review Advisory" in html_str
