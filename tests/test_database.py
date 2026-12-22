"""Unit tests for SQLite database operations: library, deduplication, history, and settings."""

import os
import tempfile
import pytest
from plagiarism_engine.database import (
    init_db,
    add_reference,
    get_all_references,
    search_references,
    get_reference_by_id,
    delete_reference,
    save_analysis_history,
    get_analysis_history,
    get_analysis_by_id,
    delete_analysis_by_id,
    clear_all_history,
    get_setting,
    set_setting
)


@pytest.fixture
def temp_db():
    temp_dir = tempfile.mkdtemp()
    db_path = os.path.join(temp_dir, "test_veritext.db")
    init_db(db_path)
    yield db_path
    if os.path.exists(db_path):
        os.remove(db_path)


def test_reference_crud_and_deduplication(temp_db):
    # Add new reference
    ok, msg, ref_id = add_reference(
        title="Attention Is All You Need",
        text_content="The transformer architecture relies entirely on self-attention mechanisms.",
        author="Vaswani et al.",
        category="NLP",
        db_path=temp_db
    )
    assert ok is True
    assert ref_id is not None

    # Retrieve all
    refs = get_all_references(db_path=temp_db)
    assert len(refs) == 1
    assert refs[0]["title"] == "Attention Is All You Need"
    assert refs[0]["author"] == "Vaswani et al."

    # Search
    search_res = search_references("transformer", db_path=temp_db)
    assert len(search_res) == 1

    search_empty = search_references("NonExistentQueryXYZ", db_path=temp_db)
    assert len(search_empty) == 0

    # Try duplicate upload of the exact same content
    ok_dup, msg_dup, dup_id = add_reference(
        title="Attention Is All You Need - Re-upload",
        text_content="The transformer architecture relies entirely on self-attention mechanisms.",
        db_path=temp_db
    )
    assert ok_dup is False
    assert "Duplicate reference detected" in msg_dup
    assert dup_id == ref_id

    # Delete reference
    deleted = delete_reference(ref_id, db_path=temp_db)
    assert deleted is True
    assert len(get_all_references(db_path=temp_db)) == 0


def test_analysis_history_and_privacy_toggle(temp_db):
    summary = {"submitted_title": "Paper 1", "exact_matches": 2}
    report = {"summary": summary, "sentence_matches": []}

    # Save analysis
    hist_id = save_analysis_history(
        submitted_title="Paper 1",
        submitted_sha256="abcd1234efgh5678",
        ref_count=3,
        overall_lexical_similarity=0.45,
        exact_matches_count=2,
        high_sim_count=1,
        paraphrase_risk_count=0,
        citation_concerns_count=1,
        summary_dict=summary,
        report_dict=report,
        db_path=temp_db
    )
    assert hist_id is not None

    history_list = get_analysis_history(db_path=temp_db)
    assert len(history_list) == 1
    assert history_list[0]["submitted_title"] == "Paper 1"

    # Fetch full report
    full_entry = get_analysis_by_id(hist_id, db_path=temp_db)
    assert full_entry is not None
    assert full_entry["summary_dict"]["submitted_title"] == "Paper 1"

    # Test privacy toggle: disable persistence
    set_setting("history_persistence", "false", db_path=temp_db)
    assert get_setting("history_persistence", db_path=temp_db) == "false"

    new_hist_id = save_analysis_history(
        submitted_title="Paper 2 - Private",
        submitted_sha256="1111222233334444",
        ref_count=1,
        overall_lexical_similarity=0.10,
        exact_matches_count=0,
        high_sim_count=0,
        paraphrase_risk_count=0,
        citation_concerns_count=0,
        summary_dict={"submitted_title": "Paper 2 - Private"},
        report_dict={},
        db_path=temp_db
    )
    # Should not save when disabled
    assert new_hist_id is None
    assert len(get_analysis_history(db_path=temp_db)) == 1

    # Clear all history
    cleared = clear_all_history(db_path=temp_db)
    assert cleared is True
    assert len(get_analysis_history(db_path=temp_db)) == 0
