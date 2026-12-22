"""End-to-End Integration Verification Script for VeriText AI."""

import os
import json
from plagiarism_engine.database import init_db, add_reference, get_all_references, save_analysis_history, get_analysis_by_id
from plagiarism_engine.pipeline import run_plagiarism_analysis
from plagiarism_engine.report_generator import generate_matches_dataframe, export_report_csv, export_report_json, export_report_html

def test_full_pipeline():
    print("=== Initializing VeriText AI System ===")
    init_db("veritext.db")

    # Load synthetic references
    with open("sample_data/source_paper_ai.txt", "r", encoding="utf-8") as f:
        ref_ai = f.read()
    with open("sample_data/source_paper_ethics.txt", "r", encoding="utf-8") as f:
        ref_eth = f.read()

    # Add to Reference Library
    ok1, msg1, id1 = add_reference(
        title="Foundations of Artificial Intelligence & Deep Neural Networks",
        text_content=ref_ai,
        author="Academic AI Group",
        category="Academic"
    )
    print(f"Reference 1: {msg1} (ID: {id1})")

    ok2, msg2, id2 = add_reference(
        title="Scholarly Ethics, Peer Review and Academic Integrity",
        text_content=ref_eth,
        author="Research Ethics Council",
        category="Academic"
    )
    print(f"Reference 2: {msg2} (ID: {id2})")

    # Load synthetic mixed submission
    with open("sample_data/submitted_mixed_assignment.txt", "r", encoding="utf-8") as f:
        submitted_text = f.read()

    active_refs = [
        {"id": id1, "title": "Foundations of Artificial Intelligence", "text": ref_ai},
        {"id": id2, "title": "Scholarly Ethics and Integrity", "text": ref_eth}
    ]

    print("\n=== Executing Multi-Layered Plagiarism Analysis ===")
    report = run_plagiarism_analysis(
        submitted_title="CS601 AI Term Paper — Neural Attributions",
        submitted_text=submitted_text,
        references=active_refs,
        enable_semantic=True
    )

    summary = report["summary"]
    print(f"\nDocument Title: {summary['submitted_title']}")
    print(f"Total Sentences: {summary['total_sentences']}")
    print(f"Peak Lexical Similarity: {summary['overall_lexical_similarity']*100:.1f}%")
    print(f"Exact Verbatim Matches: {summary['exact_matches']}")
    print(f"Paraphrase Risks Detected: {summary['paraphrase_risks']}")
    print(f"Citation Concerns Flagged: {summary['citation_concerns']}")
    print(f"Semantic Model Status: {summary['semantic_model_status']}")

    print("\n=== Sentence-by-Sentence Audit Matrix ===")
    for s in report["sentence_matches"]:
        idx = s["submitted_index"] + 1
        cat = s["classification"]
        lex = f"{s['lexical_similarity']*100:.1f}%"
        sem = f"{s['semantic_similarity']*100:.1f}%" if s['semantic_similarity'] is not None else "N/A"
        ref = s["best_ref_title"]
        rules = [f['rule_name'] for f in s['flags']]
        print(f"Sentence #{idx} [{cat}] Lex={lex}, Sem={sem} | Ref='{ref}'")
        print(f"   Text: \"{s['submitted_original']}\"")
        if rules:
            print(f"   Fired Rules: {', '.join(rules)}")

    print("\n=== AI Review Assistant Guidance ===")
    guidance = report["review_guidance"]
    print(f"Overall Status: {guidance['overall_status']}")
    for act in guidance.get("action_items", []):
        print(f"   • [{act['priority']}] {act['title']}: {act['description']}")

    # Save to SQLite history
    hist_id = save_analysis_history(
        submitted_title=summary["submitted_title"],
        submitted_sha256=summary["submitted_sha256"],
        ref_count=summary["reference_count"],
        overall_lexical_similarity=summary["overall_lexical_similarity"],
        exact_matches_count=summary["exact_matches"],
        high_sim_count=summary["high_similarity_matches"],
        paraphrase_risk_count=summary["paraphrase_risks"],
        citation_concerns_count=summary["citation_concerns"],
        summary_dict=summary,
        report_dict=report
    )
    print(f"\nSaved analysis to SQLite history with Run ID: #{hist_id}")

    # Test Exports
    df = generate_matches_dataframe(report)
    csv_out = export_report_csv(df)
    json_out = export_report_json(report)
    html_out = export_report_html(report)

    with open("scratch/sample_exported_report.html", "w", encoding="utf-8") as f:
        f.write(html_out)

    print(f"Generated CSV ({len(csv_out)} bytes), JSON ({len(json_out)} bytes), HTML ({len(html_out)} bytes).")
    print("SUCCESS: End-to-end pipeline verified!")

if __name__ == "__main__":
    test_full_pipeline()
