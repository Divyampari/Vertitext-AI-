"""Unit tests for file extraction, size limits, format validation, and duplicate hashing."""

import pytest
from plagiarism_engine.file_extraction import (
    extract_document,
    extract_from_txt,
    compute_sha256
)


def test_txt_extraction_success():
    content = "This is a clean sample research text for extraction testing.".encode("utf-8")
    res = extract_document(content, "test_doc.txt")
    assert res["success"] is True
    assert "clean sample research text" in res["text"]
    assert res["sha256"] == compute_sha256(content)
    assert res["file_size"] == len(content)


def test_invalid_file_format_rejection():
    content = b"Some random binary bytes"
    res = extract_document(content, "script.exe")
    assert res["success"] is False
    assert "Unsupported file extension '.exe'" in res["error"]

    res_doc = extract_document(content, "legacy.doc")
    assert res_doc["success"] is False
    assert "Legacy binary .doc format is not supported" in res_doc["error"]


def test_file_size_limit_rejection():
    # Set limit to 100 bytes and pass 200 bytes
    large_content = b"A" * 200
    res = extract_document(large_content, "large.txt", max_size_bytes=100)
    assert res["success"] is False
    assert "exceeds maximum allowed limit" in res["error"]


def test_sha256_deterministic():
    content_a = b"Exact same academic sentence."
    content_b = b"Exact same academic sentence."
    content_c = b"Different sentence altogether."

    hash_a = compute_sha256(content_a)
    hash_b = compute_sha256(content_b)
    hash_c = compute_sha256(content_c)

    assert hash_a == hash_b
    assert hash_a != hash_c
    assert len(hash_a) == 64
