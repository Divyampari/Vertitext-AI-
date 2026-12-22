"""Rule-based reasoning engine for VeriText AI.

Implements transparent, configurable IF-THEN rules for academic similarity analysis:
- R1: Exact Match Overlap
- R2: Semantic Paraphrase Risk (High semantic + Low lexical)
- R3: Potential Missing Citation / Unattributed Similarity
- R4: Quoted Passage Attribution Review
- R5: Common Academic Boilerplate / Short Phrase
- R6: Extraction Integrity Warning
- R7: Zero Reference Baseline
"""

from typing import List, Dict, Any, Optional

DEFAULT_THRESHOLDS = {
    "exact_match": True,
    "paraphrase_semantic_min": 0.72,
    "paraphrase_lexical_max": 0.45,
    "unattributed_lexical_min": 0.60,
    "unattributed_semantic_min": 0.78,
    "short_phrase_word_count": 6,
    "min_document_words": 15
}


class PlagiarismRulesEngine:
    """Configurable symbolic reasoning engine producing explainable academic integrity flags."""

    def __init__(self, thresholds: Optional[Dict[str, Any]] = None):
        self.thresholds = dict(DEFAULT_THRESHOLDS)
        if thresholds:
            self.thresholds.update(thresholds)

    def evaluate_sentence_match(
        self,
        sub_sent: Dict[str, Any],
        lexical_match: Dict[str, Any],
        semantic_match: Optional[Dict[str, Any]],
        citation_info: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Evaluate a single submitted sentence against all symbolic rules.

        Returns a list of fired rules with supporting evidence and suggested reviewer actions.
        """
        flags = []
        is_exact = lexical_match.get("is_exact_match", False)
        lex_sim = lexical_match.get("lexical_similarity", 0.0)
        sem_sim = semantic_match.get("semantic_similarity") if semantic_match else None
        sem_available = semantic_match.get("is_available", False) if semantic_match else False

        word_count = sub_sent.get("word_count", 0)
        has_nearby_cit = citation_info.get("has_nearby_citation", False)
        has_quote = citation_info.get("has_quote", False)
        ref_title = lexical_match.get("best_ref_title") or (semantic_match.get("semantic_ref_title") if semantic_match else "Unknown Reference")

        # Rule 1: Exact Match Overlap
        if is_exact:
            flags.append({
                "rule_id": "RULE-01-EXACT",
                "rule_name": "Verbatim Exact Overlap",
                "severity": "Critical",
                "condition_met": "Sentence matches reference passage exactly (normalized match = 100%).",
                "evidence": f"Matches reference '{ref_title}' word-for-word.",
                "suggested_action": "Inspect primary source. If intended as a quotation, enclose in quotation marks and attribute formal citation."
            })

        # Rule 2: Semantic Paraphrase Risk (High Semantic + Low Lexical)
        if (
            sem_available and sem_sim is not None and
            sem_sim >= self.thresholds["paraphrase_semantic_min"] and
            lex_sim <= self.thresholds["paraphrase_lexical_max"] and
            not is_exact and
            word_count >= self.thresholds["short_phrase_word_count"]
        ):
            flags.append({
                "rule_id": "RULE-02-PARAPHRASE",
                "rule_name": "Potential Paraphrase Risk",
                "severity": "High",
                "condition_met": f"High semantic similarity ({sem_sim*100:.1f}%) with low lexical overlap ({lex_sim*100:.1f}%).",
                "evidence": f"Meaning aligns closely with reference '{ref_title}', though vocabulary has been altered.",
                "suggested_action": "Verify if the original idea was sourced from this reference. Ensure proper academic attribution is credited."
            })

        # Rule 3: Unattributed Similarity
        is_substantially_similar = (
            lex_sim >= self.thresholds["unattributed_lexical_min"] or
            (sem_available and sem_sim is not None and sem_sim >= self.thresholds["unattributed_semantic_min"])
        )
        if is_substantially_similar and not has_nearby_cit and not has_quote and not is_exact:
            flags.append({
                "rule_id": "RULE-03-UNATTRIBUTED",
                "rule_name": "Unattributed Text Similarity",
                "severity": "High",
                "condition_met": "Passage exhibits substantial similarity to reference but lacks in-text citation within proximity.",
                "evidence": f"Similarity score: Lexical={lex_sim*100:.1f}%, Semantic={f'{sem_sim*100:.1f}%' if sem_sim is not None else 'N/A'}. No citations detected.",
                "suggested_action": "Add an appropriate academic in-text citation (e.g. Author-Year or bracketed reference number) if referencing external concepts."
            })

        # Rule 4: Quoted Passage Review
        if has_quote and (lex_sim >= 0.50 or (sem_available and sem_sim is not None and sem_sim >= 0.70)):
            flags.append({
                "rule_id": "RULE-04-QUOTATION",
                "rule_name": "Quoted Passage Attribution Verification",
                "severity": "Info",
                "condition_met": "Passage contains quotation marks and matches reference content.",
                "evidence": f"Quoted text found: {citation_info.get('nearby_citation_matches', ['Direct quotation'])}",
                "suggested_action": "Confirm that the quotation is verbatim accurate and that page numbers or citation identifiers are appended."
            })

        # Rule 5: Short Phrase / Boilerplate
        if word_count < self.thresholds["short_phrase_word_count"] and not is_exact and lex_sim > 0.40:
            flags.append({
                "rule_id": "RULE-05-BOILERPLATE",
                "rule_name": "Common Phrase / Boilerplate Overlap",
                "severity": "Low",
                "condition_met": f"Sentence is short ({word_count} words) with common lexical patterns.",
                "evidence": "Short academic transitional sentence or formulaic phrasing.",
                "suggested_action": "Likely standard academic vocabulary. Reviewer can safely dismiss if not an original technical claim."
            })

        return flags

    def evaluate_document_level(
        self,
        submitted_word_count: int,
        num_references: int,
        extraction_warnings: List[str]
    ) -> List[Dict[str, Any]]:
        """Evaluate document-level baseline conditions."""
        doc_flags = []

        if num_references == 0:
            doc_flags.append({
                "rule_id": "RULE-07-NO-REFS",
                "rule_name": "Zero Reference Baseline",
                "severity": "Critical",
                "condition_met": "No reference documents provided.",
                "evidence": "0 reference documents configured in current analysis.",
                "suggested_action": "Upload reference papers or select documents from the local Reference Library to perform similarity checking."
            })

        if submitted_word_count < self.thresholds["min_document_words"]:
            doc_flags.append({
                "rule_id": "RULE-06-INSUFFICIENT-TEXT",
                "rule_name": "Insufficient Document Length",
                "severity": "Warning",
                "condition_met": f"Submitted text has {submitted_word_count} words (below threshold of {self.thresholds['min_document_words']}).",
                "evidence": "Document is too brief for reliable statistical or semantic analysis.",
                "suggested_action": "Provide the full document or chapter text to ensure comprehensive coverage."
            })

        for warn in extraction_warnings:
            doc_flags.append({
                "rule_id": "RULE-06-EXTRACTION-WARN",
                "rule_name": "Document Extraction Advisory",
                "severity": "Warning",
                "condition_met": "Text extraction encountered non-standard structure or scanned content.",
                "evidence": warn,
                "suggested_action": "Check extracted text in preview. If document is a scanned PDF, apply OCR before submission."
            })

        return doc_flags
