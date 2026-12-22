"""Tests for VeriText AI Online Search & PDF Candidate Discovery Module.

Mocks external network calls to test query generation, evidence calculation,
URL validation, API parsing, and graceful error handling.
"""

import pytest
from unittest.mock import patch, MagicMock

from plagiarism_engine.online_search import (
    is_safe_public_url,
    extract_domain,
    extract_distinctive_queries,
    calculate_evidence_similarity,
    query_brave_search,
    perform_online_source_search,
)


def test_is_safe_public_url():
    """Verify safe URL filtering against internal or malicious hosts."""
    assert is_safe_public_url("https://en.wikipedia.org/wiki/Machine_learning") is True
    assert is_safe_public_url("http://example.edu/paper.pdf") is True
    assert is_safe_public_url("http://localhost:8080/secret") is False
    assert is_safe_public_url("http://127.0.0.1/admin") is False
    assert is_safe_public_url("file:///etc/passwd") is False
    assert is_safe_public_url("ftp://ftp.example.com") is False
    assert is_safe_public_url("") is False
    assert is_safe_public_url(None) is False


def test_extract_domain():
    """Verify clean domain extraction."""
    assert extract_domain("https://www.nature.com/articles/s41586-020-2649-2") == "www.nature.com"
    assert extract_domain("http://arxiv.org/pdf/2103.00020.pdf") == "arxiv.org"
    assert extract_domain("invalid-url") == "invalid-url"


def test_extract_distinctive_queries():
    """Verify informative excerpt extraction for search queries."""
    sample_text = (
        "Introduction. Thank you. "
        "Convolutional neural networks have significantly advanced computerized image processing through layered feature hierarchies. "
        "The model was evaluated using standard benchmark datasets with cross-validation protocols to ensure statistical stability. "
        "Conclusions."
    )
    queries = extract_distinctive_queries(sample_text, max_queries=2)
    assert len(queries) <= 2
    assert len(queries) > 0
    # Should select the substantive sentences, not "Introduction." or "Thank you."
    assert any("Convolutional neural networks" in q for q in queries)


def test_calculate_evidence_similarity_exact():
    """Verify exact match detection against candidate text."""
    passage = "Machine learning algorithms optimize mathematical loss functions over high dimensional parameter spaces."
    candidate_doc = "In recent years, machine learning algorithms optimize mathematical loss functions over high dimensional parameter spaces to achieve accuracy."
    
    score, match_type, is_verified, evidence = calculate_evidence_similarity(
        submitted_passage=passage,
        candidate_text=candidate_doc,
        snippet=""
    )
    assert is_verified is True
    assert match_type == "Exact Text Match"
    assert score == 1.0


def test_calculate_evidence_similarity_paraphrase():
    """Verify paraphrase and overlap detection against candidate text."""
    passage = "Deep neural architectures learn hierarchical representations from complex raw observational data."
    candidate_doc = "Artificial deep neural architectures learn hierarchical feature representations from complex raw observational data systematically."
    
    score, match_type, is_verified, evidence = calculate_evidence_similarity(
        submitted_passage=passage,
        candidate_text=candidate_doc,
        snippet=""
    )
    assert is_verified is True
    assert "Overlap" in match_type
    assert score >= 0.70


def test_calculate_evidence_similarity_snippet_only():
    """Verify fallback matching when full page is unretrievable but snippet matches."""
    passage = "Transformers rely entirely on self-attention mechanisms without recurrence or convolutions."
    snippet = "The Transformers architecture relies entirely on self-attention mechanisms without recurrence or convolutions in NLP."
    
    score, match_type, is_verified, evidence = calculate_evidence_similarity(
        submitted_passage=passage,
        candidate_text=None,
        snippet=snippet
    )
    assert is_verified is False
    assert "Snippet" in match_type
    assert score > 0.0


def test_query_brave_search_no_key():
    """Verify error return when API key is missing."""
    resp = query_brave_search("test query", api_key="")
    assert "error" in resp


@patch("plagiarism_engine.online_search.requests.get")
def test_query_brave_search_success(mock_get):
    """Verify successful parsing of Brave Search response."""
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "web": {
            "results": [
                {
                    "title": "Attention Is All You Need",
                    "url": "https://arxiv.org/abs/1706.03762",
                    "description": "We propose a new simple network architecture, the Transformer..."
                }
            ]
        }
    }
    mock_get.return_value = mock_resp

    res = query_brave_search("Attention Is All You Need", api_key="fake-test-key")
    assert "web" in res
    assert len(res["web"]["results"]) == 1
    assert res["web"]["results"][0]["title"] == "Attention Is All You Need"


@patch("plagiarism_engine.online_search.requests.get")
def test_query_brave_search_401(mock_get):
    """Verify handling of invalid API key."""
    mock_resp = MagicMock()
    mock_resp.status_code = 401
    mock_get.return_value = mock_resp

    res = query_brave_search("test", api_key="invalid-key")
    assert "error" in res
    assert "401" in res["error"]


def test_perform_online_source_search_unconfigured():
    """Verify safe fallback behavior when no API key is provided."""
    with patch("plagiarism_engine.online_search.get_brave_api_key", return_value=None):
        res = perform_online_source_search("Some sample academic document text for testing.")
        assert res["is_configured"] is False
        assert res["api_key_present"] is False
        assert len(res["web_matches"]) == 0
        assert "setup_instructions" in res


@patch("plagiarism_engine.online_search.get_brave_api_key", return_value="fake-valid-key")
@patch("plagiarism_engine.online_search.query_brave_search")
@patch("plagiarism_engine.online_search.safe_fetch_page_text")
def test_perform_online_source_search_with_mocked_results(mock_fetch, mock_query, mock_key):
    """Verify end-to-end execution of search pipeline with mocked provider."""
    mock_query.return_value = {
        "web": {
            "results": [
                {
                    "title": "Academic Research on Machine Learning",
                    "url": "https://example.edu/ml-paper.html",
                    "description": "Comprehensive study exploring artificial neural networks and gradient descent.",
                },
                {
                    "title": "Deep Learning Survey PDF",
                    "url": "https://example.org/survey.pdf",
                    "description": "Comprehensive survey of deep learning architectures and methodologies.",
                }
            ]
        }
    }
    mock_fetch.return_value = (
        "Comprehensive study exploring artificial neural networks and gradient descent optimization.",
        "Successfully extracted webpage text"
    )

    doc_text = (
        "Machine learning models utilize gradient descent optimization to iteratively adjust parameter weights. "
        "Artificial neural networks process inputs across hidden layers to construct predictive representations."
    )

    res = perform_online_source_search(doc_text, max_queries=1, verify_pages=True, include_pdf_search=True)
    assert res["is_configured"] is True
    assert res["api_key_present"] is True
    assert len(res["queries_run"]) > 0
    assert len(res["web_matches"]) > 0
    assert len(res["pdf_candidates"]) > 0
    assert res["pdf_candidates"][0]["is_pdf"] is True
