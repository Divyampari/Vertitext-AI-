"""AI Review Assistant module for VeriText AI.

Features:
- 100% Offline, deterministic academic reasoning assistant.
- Evidence-grounded synthesis of analysis findings.
- Generates clear action items for students and academic reviewers:
  - Critical verbatim passages to inspect
  - Paraphrasing risks requiring source verification
  - Missing citations / attribution gaps
  - Safe-to-dismiss boilerplate and transitional phrases
  - Epistemic limitations and disclaimers
- Strict guardrails: No hallucinated citations, no definitive plagiarism accusations.
"""

from typing import List, Dict, Any


def generate_review_guidance(analysis_report: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze the complete report and generate deterministic, evidence-grounded review guidance."""
    summary = analysis_report.get("summary", {})
    sentence_matches = analysis_report.get("sentence_matches", [])
    doc_similarity = analysis_report.get("doc_similarity", {})

    total_sentences = summary.get("total_sentences", 0)
    exact_matches = [s for s in sentence_matches if s.get("classification") == "Exact match"]
    paraphrase_risks = [s for s in sentence_matches if s.get("classification") == "Possible paraphrase"]
    high_sims = [s for s in sentence_matches if s.get("classification") == "High similarity"]
    unattributed = [
        s for s in sentence_matches
        if any(f.get("rule_id") == "RULE-03-UNATTRIBUTED" for f in s.get("flags", []))
    ]
    boilerplates = [
        s for s in sentence_matches
        if any(f.get("rule_id") == "RULE-05-BOILERPLATE" for f in s.get("flags", []))
    ]

    action_items = []
    source_recommendations = []
    citation_notes = []
    boilerplate_notes = []

    # 1. Critical verbatim matches
    if exact_matches:
        action_items.append({
            "priority": "Critical",
            "title": f"Review {len(exact_matches)} Verbatim Sentence(s)",
            "description": (
                f"Found {len(exact_matches)} sentence(s) that match reference passages word-for-word. "
                "These must either be converted into properly formatted block/inline quotations with exact page numbers, "
                "or completely rewritten in the author's own independent voice."
            ),
            "sentence_indices": [s.get("submitted_index", 0) + 1 for s in exact_matches[:5]]
        })

    # 2. Paraphrasing concerns
    if paraphrase_risks:
        action_items.append({
            "priority": "High",
            "title": f"Attribution Needed for {len(paraphrase_risks)} Potential Paraphrase(s)",
            "description": (
                f"Identified {len(paraphrase_risks)} passage(s) where vocabulary was altered but underlying "
                "sentence semantics and conceptual arguments match reference sources closely. "
                "Ensure an in-text citation credits the source of these arguments."
            ),
            "sentence_indices": [s.get("submitted_index", 0) + 1 for s in paraphrase_risks[:5]]
        })

    # 3. Unattributed similarity
    if unattributed:
        citation_notes.append(
            f"Detected {len(unattributed)} passage(s) with elevated similarity that do not have an in-text "
            "citation pattern (e.g. '[1]' or '(Author, Year)') within their immediate sentence context."
        )

    # 4. Reference breakdown
    ref_counts: Dict[str, int] = {}
    for s in exact_matches + high_sims + paraphrase_risks:
        ref_title = s.get("best_ref_title")
        if ref_title and ref_title != "None":
            ref_counts[ref_title] = ref_counts.get(ref_title, 0) + 1

    for title, count in sorted(ref_counts.items(), key=lambda x: x[1], reverse=True)[:3]:
        source_recommendations.append({
            "reference_title": title,
            "flagged_passage_count": count,
            "guidance": f"Reference '{title}' accounts for {count} flagged passage(s). Conduct a side-by-side comparison with this source."
        })

    # 5. Boilerplate dismissals
    if boilerplates:
        boilerplate_notes.append(
            f"{len(boilerplates)} short sentence(s) were identified as standard academic phrasing or transitional terminology. "
            "These do not constitute plagiarism and can typically be dismissed by the evaluator."
        )

    # Overall synthesis risk level
    if exact_matches or len(paraphrase_risks) >= 3 or len(high_sims) >= 4:
        overall_status = "Substantial Revisions Recommended"
        status_color = "red"
    elif paraphrase_risks or high_sims or unattributed:
        overall_status = "Moderate Similarity — Attribution Polish Required"
        status_color = "amber"
    else:
        overall_status = "Low Similarity Profile — Minimal Integrity Concerns"
        status_color = "green"

    limitations = [
        "VeriText AI compares text solely against the reference documents uploaded or stored in the local library.",
        "The system does not search proprietary internet databases, paywalled journals, or unpublished student repositories.",
        "Calculated similarity percentages represent textual overlap and do not inherently prove academic dishonesty.",
        "Legitimate technical terminology, common formulas, and direct quotations will register as similar text."
    ]

    return {
        "overall_status": overall_status,
        "status_color": status_color,
        "action_items": action_items,
        "source_recommendations": source_recommendations,
        "citation_notes": citation_notes,
        "boilerplate_notes": boilerplate_notes,
        "limitations": limitations
    }
