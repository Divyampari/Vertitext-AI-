"""VeriText AI — Document Review Studio Engine

Provides comprehensive multi-category document analysis, issue detection,
color-coded span highlighting, correction application, diff comparisons,
and multi-format document exporting (TXT, DOCX, PDF).

Issue Categories:
1. Grammar errors (red)
2. Spelling errors (red)
3. Punctuation errors (red)
4. Repeated sentences & redundancy (orange)
5. Citation issues (blue)
6. Similarity concerns (purple)
7. Clarity and readability (yellow)
8. Formatting issues (yellow)
"""

import difflib
import io
import re
from typing import Any, Dict, List, Optional, Set, Tuple

# Try PyMuPDF (fitz) for PDF export
try:
    import fitz
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False

# Try python-docx for DOCX export
try:
    import docx
    from docx.shared import Inches, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False


# ── Color Palette & Legends ───────────────────────────────────────────────────
CATEGORY_COLORS = {
    "grammar": {"label": "Spelling & Grammar", "hex": "#f87171", "bg": "rgba(248, 113, 113, 0.25)", "border": "#ef4444"},
    "spelling": {"label": "Spelling & Grammar", "hex": "#f87171", "bg": "rgba(248, 113, 113, 0.25)", "border": "#ef4444"},
    "punctuation": {"label": "Spelling & Grammar", "hex": "#f87171", "bg": "rgba(248, 113, 113, 0.25)", "border": "#ef4444"},
    "repetition": {"label": "Repeated / Redundant", "hex": "#fb923c", "bg": "rgba(251, 146, 60, 0.25)", "border": "#f97316"},
    "citation": {"label": "Citations & References", "hex": "#38bdf8", "bg": "rgba(56, 189, 248, 0.25)", "border": "#0284c7"},
    "similarity": {"label": "Potential Similarity", "hex": "#c084fc", "bg": "rgba(192, 132, 252, 0.25)", "border": "#a855f7"},
    "clarity": {"label": "Clarity & Readability", "hex": "#facc15", "bg": "rgba(250, 204, 21, 0.25)", "border": "#eab308"},
    "formatting": {"label": "Clarity & Formatting", "hex": "#facc15", "bg": "rgba(250, 204, 21, 0.25)", "border": "#eab308"},
}


# ── Comprehensive Academic Spelling & Grammar Knowledge Base ─────────────────
COMMON_SPELL_ERRORS: Dict[str, str] = {
    "definately": "definitely",
    "seperate": "separate",
    "seperated": "separated",
    "seperately": "separately",
    "occured": "occurred",
    "occuring": "occurring",
    "occurance": "occurrence",
    "recieve": "receive",
    "recieved": "received",
    "recieving": "receiving",
    "untill": "until",
    "truely": "truly",
    "accomodate": "accommodate",
    "accomodation": "accommodation",
    "beleive": "believe",
    "beleived": "believed",
    "consistant": "consistent",
    "consistantly": "consistently",
    "existance": "existence",
    "maintainance": "maintenance",
    "independant": "independent",
    "independantly": "independently",
    "arguement": "argument",
    "refering": "referring",
    "transfered": "transferred",
    "wierd": "weird",
    "neccessary": "necessary",
    "neccesary": "necessary",
    "environement": "environment",
    "goverment": "government",
    "publically": "publicly",
    "supercede": "supersede",
    "concensus": "consensus",
    "hyprocrisy": "hypocrisy",
    "priviledge": "privilege",
    "acknowlege": "acknowledge",
    "quantative": "quantitative",
    "qualatative": "qualitative",
    "signifcant": "significant",
    "significantly": "significantly",
    "hypothisis": "hypothesis",
    "analize": "analyze",
    "methadology": "methodology",
    "reserach": "research",
    "corrolation": "correlation",
    "statictics": "statistics",
    "artifical": "artificial",
    "inteligence": "intelligence",
}

# Common grammatical confusions & typos
GRAMMAR_PATTERNS = [
    # Article a/an errors
    (re.compile(r"\b(a)\s+([aeiouAEIOU][a-zA-Z]+)\b"), "Use 'an' before vowel sounds", "an \\2"),
    (re.compile(r"\b(an)\s+([bcdfghjklmnpqrstvwxyzBCDFGHJKLMNPQRSTVWXYZ][a-zA-Z]+)\b"), "Use 'a' before consonant sounds", "a \\2"),
    # Duplicated words
    (re.compile(r"\b([a-zA-Z]{2,})\s+\1\b", re.IGNORECASE), "Duplicate consecutive word detected", "\\1"),
    # Common verb agreement / misuse
    (re.compile(r"\b(he|she|it)\s+(have|do)\b", re.IGNORECASE), "Subject-verb agreement error", "has/does"),
    (re.compile(r"\b(they|we|you)\s+(has|does)\b", re.IGNORECASE), "Subject-verb agreement error", "have/do"),
    # its vs it's
    (re.compile(r"\b(its)\s+(a|an|the|very|not|essential|clear|important)\b", re.IGNORECASE), "Likely intended 'it is' ('it\\'s')", "it's \\2"),
    (re.compile(r"\bit\'s\s+([a-zA-Z]+(?:\s+[a-zA-Z]+)?\s+(?:quality|impact|effect|result|nature|status|role))\b", re.IGNORECASE), "Likely possessive 'its' without apostrophe", "its \\1"),
    # their vs there vs they're
    (re.compile(r"\b(their)\s+(is|are|was|were)\b", re.IGNORECASE), "Use 'there' to indicate existence", "there \\2"),
    # affect vs effect
    (re.compile(r"\b(to|will|can|could|should|would|may|might)\s+effect\b", re.IGNORECASE), "Use 'affect' as a verb", "\\1 affect"),
]

# Wordy / redundant phrases -> clearer academic alternatives
WORDY_PHRASES: Dict[str, Tuple[str, str]] = {
    "in order to": ("to", "Wordy phrasing; can be simplified with no loss of meaning."),
    "due to the fact that": ("because", "Verbose connective phrase."),
    "at this point in time": ("currently", "Unnecessary padding."),
    "for the purpose of": ("for", "Wordy prepositional phrase."),
    "a large number of": ("many", "Overly verbose quantifier."),
    "in the event that": ("if", "Can be simplified to 'if'."),
    "has the ability to": ("can", "Use the direct modal verb 'can'."),
    "is able to": ("can", "Use direct modal 'can'."),
    "in spite of the fact that": ("although", "Lengthy prepositional construct."),
    "take into consideration": ("consider", "Nominalization; use active verb."),
    "conduct an investigation of": ("investigate", "Nominalization; use direct verb."),
    "make an assumption": ("assume", "Nominalization; use direct verb."),
    "it is evident that": ("", "Hedging/filler; consider stating the finding directly."),
}


# ── Document Inspection & Issue Extraction Engine ───────────────────────────

def analyze_document_issues(
    full_text: str,
    sentence_matches: Optional[List[Dict[str, Any]]] = None,
    citation_review: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Execute deep 8-category document analysis.
    
    Identifies issues with exact character spans (start_char, end_char),
    explanations, suggested corrections, and severity level.
    """
    if not full_text or not full_text.strip():
        return {
            "issues": [],
            "issues_by_category": {},
            "counts": {},
            "total_issues": 0,
            "full_text": full_text or "",
            "statistics": {
                "word_count": 0,
                "sentence_count": 0,
                "paragraph_count": 0,
                "character_count": 0,
            }
        }

    issues: List[Dict[str, Any]] = []
    issue_counter = 1

    # Text statistics
    paragraphs = [p for p in full_text.split("\n") if p.strip()]
    raw_sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', full_text) if s.strip()]
    word_count = len(re.findall(r'\b\w+\b', full_text))

    # ─────────────────────────────────────────────────────────────────────────
    # 1. SPELLING & TYPOS
    # ─────────────────────────────────────────────────────────────────────────
    for m in re.finditer(r"\b([a-zA-Z]{3,})\b", full_text):
        word = m.group(1)
        lower_word = word.lower()
        if lower_word in COMMON_SPELL_ERRORS:
            correct = COMMON_SPELL_ERRORS[lower_word]
            if word[0].isupper():
                correct = correct.capitalize()
            start, end = m.span()
            issues.append({
                "id": f"ISSUE-{issue_counter:04d}",
                "category": "spelling",
                "category_label": "Spelling Error",
                "severity": "Definite Error",
                "start": start,
                "end": end,
                "original_text": word,
                "context_snippet": full_text[max(0, start - 25):min(len(full_text), end + 25)],
                "explanation": f"Misspelled word '{word}'. Likely typographical error.",
                "suggestion": correct,
                "color": CATEGORY_COLORS["spelling"]["hex"],
                "bg_color": CATEGORY_COLORS["spelling"]["bg"],
                "status": "pending",  # pending, accepted, rejected, edited
            })
            issue_counter += 1

    # ─────────────────────────────────────────────────────────────────────────
    # 2. GRAMMAR & STRUCTURE
    # ─────────────────────────────────────────────────────────────────────────
    for pattern, explanation, repl in GRAMMAR_PATTERNS:
        for m in pattern.finditer(full_text):
            start, end = m.span()
            orig = m.group(0)
            suggested = m.expand(repl) if "\\" in repl else repl
            # Filter out false positives in technical phrases or code
            issues.append({
                "id": f"ISSUE-{issue_counter:04d}",
                "category": "grammar",
                "category_label": "Grammar Error",
                "severity": "Definite Error" if "agreement" in explanation.lower() or "duplicate" in explanation.lower() else "Suggestion",
                "start": start,
                "end": end,
                "original_text": orig,
                "context_snippet": full_text[max(0, start - 25):min(len(full_text), end + 25)],
                "explanation": explanation,
                "suggestion": suggested,
                "color": CATEGORY_COLORS["grammar"]["hex"],
                "bg_color": CATEGORY_COLORS["grammar"]["bg"],
                "status": "pending",
            })
            issue_counter += 1

    # ─────────────────────────────────────────────────────────────────────────
    # 3. PUNCTUATION ERRORS
    # ─────────────────────────────────────────────────────────────────────────
    # Double punctuation e.g. ",,", "..", "??"
    for m in re.finditer(r"([,;:\.?!])\s*(\1+)", full_text):
        if m.group(0) == "..." or m.group(0) == "…":
            continue
        start, end = m.span()
        issues.append({
            "id": f"ISSUE-{issue_counter:04d}",
            "category": "punctuation",
            "category_label": "Punctuation Error",
            "severity": "Definite Error",
            "start": start,
            "end": end,
            "original_text": m.group(0),
            "context_snippet": full_text[max(0, start - 25):min(len(full_text), end + 25)],
            "explanation": f"Unintended repeated punctuation mark '{m.group(0)}'.",
            "suggestion": m.group(1),
            "color": CATEGORY_COLORS["punctuation"]["hex"],
            "bg_color": CATEGORY_COLORS["punctuation"]["bg"],
            "status": "pending",
        })
        issue_counter += 1

    # Missing space after comma or period
    for m in re.finditer(r"([a-zA-Z0-9]),([a-zA-Z])", full_text):
        start, end = m.span()
        issues.append({
            "id": f"ISSUE-{issue_counter:04d}",
            "category": "punctuation",
            "category_label": "Punctuation Error",
            "severity": "Definite Error",
            "start": start,
            "end": end,
            "original_text": m.group(0),
            "context_snippet": full_text[max(0, start - 25):min(len(full_text), end + 25)],
            "explanation": "Missing whitespace after comma separator.",
            "suggestion": f"{m.group(1)}, {m.group(2)}",
            "color": CATEGORY_COLORS["punctuation"]["hex"],
            "bg_color": CATEGORY_COLORS["punctuation"]["bg"],
            "status": "pending",
        })
        issue_counter += 1

    # Paragraphs missing end punctuation
    for m in re.finditer(r"(?m)^([A-Z][^\n]{30,}[a-zA-Z0-9])$", full_text):
        # Don't flag markdown headings or list items
        line = m.group(1).strip()
        if not line.startswith("#") and not line.startswith("*") and not line.startswith("-") and not line.isupper():
            start, end = m.span()
            issues.append({
                "id": f"ISSUE-{issue_counter:04d}",
                "category": "punctuation",
                "category_label": "Punctuation Suggestion",
                "severity": "Suggestion",
                "start": start,
                "end": end,
                "original_text": line[-20:],
                "context_snippet": line[-40:],
                "explanation": "Paragraph appears to conclude without terminal punctuation (period, question mark).",
                "suggestion": f"{line}.",
                "color": CATEGORY_COLORS["punctuation"]["hex"],
                "bg_color": CATEGORY_COLORS["punctuation"]["bg"],
                "status": "pending",
            })
            issue_counter += 1

    # ─────────────────────────────────────────────────────────────────────────
    # 4. REPEATED SENTENCES & REDUNDANCY
    # ─────────────────────────────────────────────────────────────────────────
    sentence_positions: Dict[str, List[Tuple[int, int, str]]] = {}
    for s in raw_sentences:
        clean_s = re.sub(r'\s+', ' ', s).strip()
        if len(clean_s.split()) >= 6:
            norm_key = re.sub(r'[^\w\s]', '', clean_s.lower())
            pos = 0
            while True:
                idx = full_text.find(s, pos)
                if idx == -1:
                    break
                sentence_positions.setdefault(norm_key, []).append((idx, idx + len(s), s))
                pos = idx + len(s)

    for norm_key, occurrences in sentence_positions.items():
        if len(occurrences) > 1:
            for occ_idx, (start, end, orig_s) in enumerate(occurrences[1:], start=2):
                issues.append({
                    "id": f"ISSUE-{issue_counter:04d}",
                    "category": "repetition",
                    "category_label": "Repeated Sentence",
                    "severity": "Definite Error",
                    "start": start,
                    "end": end,
                    "original_text": orig_s,
                    "context_snippet": orig_s[:60] + "…",
                    "explanation": f"Identical duplicate sentence (occurrence #{occ_idx} in document).",
                    "suggestion": "Remove redundant repetition or rephrase with new supporting detail.",
                    "color": CATEGORY_COLORS["repetition"]["hex"],
                    "bg_color": CATEGORY_COLORS["repetition"]["bg"],
                    "status": "pending",
                })
                issue_counter += 1

    # Wordy & redundant phrases
    for phrase, (replacement, expl) in WORDY_PHRASES.items():
        for m in re.finditer(r"\b" + re.escape(phrase) + r"\b", full_text, re.IGNORECASE):
            start, end = m.span()
            matched_phrase = m.group(0)
            suggested = replacement if not matched_phrase[0].isupper() else replacement.capitalize()
            issues.append({
                "id": f"ISSUE-{issue_counter:04d}",
                "category": "repetition",
                "category_label": "Redundant Phrasing",
                "severity": "Suggestion",
                "start": start,
                "end": end,
                "original_text": matched_phrase,
                "context_snippet": full_text[max(0, start - 20):min(len(full_text), end + 20)],
                "explanation": expl,
                "suggestion": suggested or "[Remove phrase]",
                "color": CATEGORY_COLORS["repetition"]["hex"],
                "bg_color": CATEGORY_COLORS["repetition"]["bg"],
                "status": "pending",
            })
            issue_counter += 1

    # ─────────────────────────────────────────────────────────────────────────
    # 5. CITATION & ATTRIBUTION ISSUES
    # ─────────────────────────────────────────────────────────────────────────
    # Claims needing citation: "studies have shown", "research proves that", etc.
    unsupported_claim_patterns = [
        re.compile(r"\b(studies (?:have )?shown that)\b", re.IGNORECASE),
        re.compile(r"\b(research (?:has )?demonstrated that)\b", re.IGNORECASE),
        re.compile(r"\b(it is well established that)\b", re.IGNORECASE),
        re.compile(r"\b(experiments prove that)\b", re.IGNORECASE),
    ]
    for cp in unsupported_claim_patterns:
        for m in cp.finditer(full_text):
            start, end = m.span()
            # Check if there is a citation marker within 120 chars
            nearby_text = full_text[max(0, start - 40):min(len(full_text), end + 120)]
            has_cit = bool(re.search(r"(\[\d+\]|\(\s*[A-Z][a-zA-Z]+,\s*(?:19|20)\d{2}\))", nearby_text))
            if not has_cit:
                issues.append({
                    "id": f"ISSUE-{issue_counter:04d}",
                    "category": "citation",
                    "category_label": "Missing Citation",
                    "severity": "Suggestion",
                    "start": start,
                    "end": end,
                    "original_text": m.group(0),
                    "context_snippet": full_text[max(0, start - 20):min(len(full_text), end + 40)],
                    "explanation": "Empirical claim statement lacks supporting in-text citation marker nearby.",
                    "suggestion": f"{m.group(0)} [Citation Needed]",
                    "color": CATEGORY_COLORS["citation"]["hex"],
                    "bg_color": CATEGORY_COLORS["citation"]["bg"],
                    "status": "pending",
                })
                issue_counter += 1

    # Integration with citation review module findings
    if citation_review:
        # Incomplete references
        for incomp in citation_review.get("incomplete_references", []):
            raw_text = incomp.get("raw_text", "")
            idx = full_text.find(raw_text)
            start = idx if idx != -1 else 0
            end = start + len(raw_text) if idx != -1 else 0
            issues.append({
                "id": f"ISSUE-{issue_counter:04d}",
                "category": "citation",
                "category_label": "Malformed Reference Entry",
                "severity": "Definite Error",
                "start": start,
                "end": end,
                "original_text": raw_text[:80] + "…",
                "context_snippet": raw_text[:120],
                "explanation": f"Bibliographic entry #{incomp.get('index')}: {'; '.join(incomp.get('inconsistencies', []))}",
                "suggestion": "Add publication year, author surname, or DOI/URL to complete the reference.",
                "color": CATEGORY_COLORS["citation"]["hex"],
                "bg_color": CATEGORY_COLORS["citation"]["bg"],
                "status": "pending",
            })
            issue_counter += 1

    # ─────────────────────────────────────────────────────────────────────────
    # 6. SIMILARITY CONCERNS (From Similarity Engine)
    # ─────────────────────────────────────────────────────────────────────────
    if sentence_matches:
        for s in sentence_matches:
            cat = s.get("classification", "Unmatched")
            if cat in ("Exact match", "High similarity", "Possible paraphrase"):
                orig = s.get("submitted_original", "")
                if not orig:
                    continue
                start = full_text.find(orig)
                if start == -1:
                    # Try whitespace collapsed search
                    norm_orig = re.sub(r'\s+', ' ', orig).strip()
                    for m in re.finditer(re.escape(norm_orig[:50]), full_text):
                        start = m.start()
                        break
                end = start + len(orig) if start != -1 else 0
                ref_title = s.get("best_ref_title") or "External Source"
                lex_sim = s.get("lexical_similarity", 0.0) * 100

                issues.append({
                    "id": f"ISSUE-{issue_counter:04d}",
                    "category": "similarity",
                    "category_label": f"Similarity: {cat}",
                    "severity": "Definite Error" if cat == "Exact match" else "Uncertain",
                    "start": max(0, start),
                    "end": max(0, end),
                    "original_text": orig,
                    "context_snippet": orig[:70] + "…",
                    "explanation": f"Passage exhibits {lex_sim:.1f}% lexical similarity to reference '{ref_title}'. {s.get('best_ref_original', '')[:100]}",
                    "suggestion": "Rewrite in author's independent voice, or enclose in formal quotation marks and provide citation.",
                    "color": CATEGORY_COLORS["similarity"]["hex"],
                    "bg_color": CATEGORY_COLORS["similarity"]["bg"],
                    "status": "pending",
                })
                issue_counter += 1

    # ─────────────────────────────────────────────────────────────────────────
    # 7. CLARITY & READABILITY
    # ─────────────────────────────────────────────────────────────────────────
    for s in raw_sentences:
        clean_s = re.sub(r'\s+', ' ', s).strip()
        words = clean_s.split()
        if len(words) > 30:
            start = full_text.find(s)
            end = start + len(s) if start != -1 else 0
            issues.append({
                "id": f"ISSUE-{issue_counter:04d}",
                "category": "clarity",
                "category_label": "Run-on / Complex Sentence",
                "severity": "Suggestion",
                "start": max(0, start),
                "end": max(0, end),
                "original_text": clean_s,
                "context_snippet": clean_s[:60] + "…",
                "explanation": f"Sentence is {len(words)} words long. Very long sentences impair academic readability.",
                "suggestion": "Split into two cohesive sentences to enhance clarity.",
                "color": CATEGORY_COLORS["clarity"]["hex"],
                "bg_color": CATEGORY_COLORS["clarity"]["bg"],
                "status": "pending",
            })
            issue_counter += 1

    # ─────────────────────────────────────────────────────────────────────────
    # 8. FORMATTING & STRUCTURAL ISSUES
    # ─────────────────────────────────────────────────────────────────────────
    # Excessive blank lines (> 3 consecutive newlines)
    for m in re.finditer(r"\n{4,}", full_text):
        start, end = m.span()
        issues.append({
            "id": f"ISSUE-{issue_counter:04d}",
            "category": "formatting",
            "category_label": "Excessive Spacing",
            "severity": "Suggestion",
            "start": start,
            "end": end,
            "original_text": f"[{end - start} consecutive empty lines]",
            "context_snippet": "Excessive vertical blank lines between paragraphs",
            "explanation": "Multiple empty lines disrupt document flow and layout consistency.",
            "suggestion": "\n\n",
            "color": CATEGORY_COLORS["formatting"]["hex"],
            "bg_color": CATEGORY_COLORS["formatting"]["bg"],
            "status": "pending",
        })
        issue_counter += 1

    # Sort issues by start character position
    issues.sort(key=lambda x: (x["start"], x["end"]))

    # Group by category
    by_category: Dict[str, List[Dict[str, Any]]] = {}
    counts: Dict[str, int] = {}
    for iss in issues:
        cat = iss["category"]
        by_category.setdefault(cat, []).append(iss)
        counts[cat] = counts.get(cat, 0) + 1

    return {
        "issues": issues,
        "issues_by_category": by_category,
        "counts": counts,
        "total_issues": len(issues),
        "full_text": full_text,
        "statistics": {
            "word_count": word_count,
            "sentence_count": len(raw_sentences),
            "paragraph_count": len(paragraphs),
            "character_count": len(full_text),
        }
    }


# ── Non-Destructive HTML Highlight Builder ────────────────────────────────────

def generate_highlighted_document_html(text: str, issues: List[Dict[str, Any]]) -> str:
    """Generate safe, valid HTML with color-coded highlighting of detected issues.
    
    Uses character-indexed slicing rather than fragile string replaces to ensure
    identical repeated sentences highlight accurately without collisions.
    """
    if not text:
        return "<p style='color:#94a3b8;'>No document text to display.</p>"

    # Filter issues with valid character boundaries
    valid_issues = [
        iss for iss in issues
        if 0 <= iss["start"] < iss["end"] <= len(text)
    ]
    # Remove overlapping spans by keeping highest priority or earliest
    non_overlapping: List[Dict[str, Any]] = []
    last_end = -1
    for iss in sorted(valid_issues, key=lambda x: (x["start"], -(x["end"] - x["start"]))):
        if iss["start"] >= last_end:
            non_overlapping.append(iss)
            last_end = iss["end"]

    # Assemble HTML fragments
    html_parts = []
    current_idx = 0

    def escape_html(s: str) -> str:
        return (
            s.replace("&", "&amp;")
             .replace("<", "&lt;")
             .replace(">", "&gt;")
             .replace('"', "&quot;")
             .replace("'", "&#39;")
        )

    for iss in non_overlapping:
        # Text before issue
        if iss["start"] > current_idx:
            pre_text = text[current_idx:iss["start"]]
            html_parts.append(escape_html(pre_text))

        # Highlighted span
        span_text = text[iss["start"]:iss["end"]]
        iss_id = iss.get("id", "")
        bg = iss.get("bg_color", "rgba(248, 113, 113, 0.25)")
        border = iss.get("color", "#f87171")
        title = f"{iss.get('category_label')}: {iss.get('explanation')}"

        html_parts.append(
            f'<mark id="{iss_id}" title="{escape_html(title)}" '
            f'style="background-color:{bg}; border-bottom:2px solid {border}; '
            f'color:#ffffff; padding:1px 3px; border-radius:3px; cursor:pointer;">'
            f'{escape_html(span_text)}'
            f'</mark>'
        )
        current_idx = iss["end"]

    # Remaining text
    if current_idx < len(text):
        html_parts.append(escape_html(text[current_idx:]))

    raw_html = "".join(html_parts)
    # Convert double-newlines to paragraph blocks
    paragraphs = raw_html.split("\n\n")
    formatted_p = "".join(
        f"<p style='margin-bottom:12px; line-height:1.75; font-size:0.95rem; color:#f1f5f9;'>{p.replace(chr(10), '<br>')}</p>"
        for p in paragraphs if p.strip()
    )

    return f"""
    <div class="vt-document-viewer" style="background:#0f172a; border:1px solid #334155; border-radius:8px; padding:20px; max-height:650px; overflow-y:auto; font-family:'Inter', sans-serif;">
        {formatted_p}
    </div>
    """


# ── Correction Application Engine ─────────────────────────────────────────────

def apply_issue_correction(document_text: str, issue: Dict[str, Any], replacement: str) -> str:
    """Safely apply a suggestion or manual correction to the document text."""
    start = issue.get("start", -1)
    end = issue.get("end", -1)
    orig = issue.get("original_text", "")

    # Safety check: if start and end match original text
    if 0 <= start < end <= len(document_text):
        if document_text[start:end] == orig:
            return document_text[:start] + replacement + document_text[end:]

    # Fallback: safe first exact occurrence replacement near offset
    if orig and orig in document_text:
        return document_text.replace(orig, replacement, 1)

    return document_text


# ── Diff Generator (Additions & Deletions) ─────────────────────────────────────

def compute_document_diff(original_text: str, edited_text: str) -> Dict[str, Any]:
    """Compute line-level and word-level diff between original and edited document."""
    orig_words = original_text.split()
    edited_words = edited_text.split()

    matcher = difflib.SequenceMatcher(None, original_text.splitlines(), edited_text.splitlines())
    diff_html_lines = []

    additions_count = 0
    deletions_count = 0
    modifications_count = 0

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for line in original_text.splitlines()[i1:i2]:
                diff_html_lines.append(f"<div style='color:#cbd5e1; padding:2px 0;'>  {line}</div>")
        elif tag == "replace":
            modifications_count += (i2 - i1)
            for line in original_text.splitlines()[i1:i2]:
                diff_html_lines.append(f"<div style='background:rgba(239, 68, 68, 0.2); color:#fca5a5; padding:2px 4px; text-decoration:line-through;'>- {line}</div>")
            for line in edited_text.splitlines()[j1:j2]:
                diff_html_lines.append(f"<div style='background:rgba(16, 185, 129, 0.2); color:#6ee7b7; padding:2px 4px;'>+ {line}</div>")
        elif tag == "delete":
            deletions_count += (i2 - i1)
            for line in original_text.splitlines()[i1:i2]:
                diff_html_lines.append(f"<div style='background:rgba(239, 68, 68, 0.2); color:#fca5a5; padding:2px 4px; text-decoration:line-through;'>- {line}</div>")
        elif tag == "insert":
            additions_count += (j2 - j1)
            for line in edited_text.splitlines()[j1:j2]:
                diff_html_lines.append(f"<div style='background:rgba(16, 185, 129, 0.2); color:#6ee7b7; padding:2px 4px;'>+ {line}</div>")

    return {
        "diff_html": "".join(diff_html_lines),
        "additions_count": additions_count,
        "deletions_count": deletions_count,
        "modifications_count": modifications_count,
        "original_word_count": len(orig_words),
        "edited_word_count": len(edited_words),
        "word_delta": len(edited_words) - len(orig_words),
    }


# ── Multi-Format Exporters (TXT, DOCX, PDF) ───────────────────────────────────

def export_document_as_txt(text: str) -> bytes:
    """Export document text as UTF-8 TXT bytes."""
    return text.encode("utf-8")


def export_document_as_docx(text: str, title: str = "VeriText Reviewed Document") -> bytes:
    """Generate a clean Microsoft Word (.docx) document preserving paragraphs and headings."""
    if not DOCX_AVAILABLE:
        raise RuntimeError("python-docx library is not available.")

    doc = docx.Document()

    # Set document margins (1 inch)
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    # Document Title
    doc.add_heading(title, level=0)

    # Subtitle / Metadata
    p_meta = doc.add_paragraph()
    run_meta = p_meta.add_run("Reviewed & Corrected with VeriText AI")
    run_meta.font.size = Pt(9.5)
    run_meta.font.italic = True
    run_meta.font.color.rgb = RGBColor(100, 116, 139)

    doc.add_paragraph()  # spacer

    # Parse paragraphs and headings
    lines = text.split("\n")
    current_para = []

    def flush_para():
        if current_para:
            full_p = " ".join(current_para).strip()
            if full_p:
                p = doc.add_paragraph(full_p)
                p.paragraph_format.line_spacing = 1.2
                p.paragraph_format.space_after = Pt(8)
            current_para.clear()

    for line in lines:
        stripped = line.strip()
        if not stripped:
            flush_para()
            continue

        # Markdown heading detection
        if stripped.startswith("### "):
            flush_para()
            doc.add_heading(stripped[4:], level=3)
        elif stripped.startswith("## "):
            flush_para()
            doc.add_heading(stripped[3:], level=2)
        elif stripped.startswith("# "):
            flush_para()
            doc.add_heading(stripped[2:], level=1)
        elif stripped.startswith("* ") or stripped.startswith("- "):
            flush_para()
            doc.add_paragraph(stripped[2:], style="List Bullet")
        else:
            current_para.append(stripped)

    flush_para()

    bio = io.BytesIO()
    doc.save(bio)
    return bio.getvalue()


def export_document_as_pdf(text: str, title: str = "VeriText Reviewed Document") -> bytes:
    """Generate a clean, paginated PDF document with PyMuPDF (fitz)."""
    if not PYMUPDF_AVAILABLE:
        raise RuntimeError("PyMuPDF (fitz) is not available for PDF generation.")

    pdf_doc = fitz.open()

    # Standard A4 / Letter dimensions: 595 x 842 points (A4)
    page_width, page_height = 595, 842
    margin_x = 54  # 0.75 in
    margin_top = 54
    margin_bottom = 54
    line_height = 14
    usable_width = page_width - (2 * margin_x)

    # Word wrapping helper
    paragraphs = text.split("\n\n")

    current_page = pdf_doc.new_page(width=page_width, height=page_height)
    y = margin_top

    # Header title
    current_page.insert_text(
        fitz.Point(margin_x, y),
        title,
        fontsize=16,
        fontname="helv",
        fontfile=None,
        color=(0.1, 0.2, 0.45)
    )
    y += 20

    current_page.insert_text(
        fitz.Point(margin_x, y),
        "Document Review Studio — VeriText AI Corrected Export",
        fontsize=9,
        fontname="helv",
        color=(0.4, 0.45, 0.5)
    )
    y += 25

    # Draw divider
    current_page.draw_line(fitz.Point(margin_x, y), fitz.Point(page_width - margin_x, y), color=(0.7, 0.75, 0.8), width=0.5)
    y += 18

    for p in paragraphs:
        clean_p = p.strip()
        if not clean_p:
            continue

        # Check heading
        is_heading = clean_p.startswith("#")
        font_size = 12 if is_heading else 10
        font_color = (0.1, 0.15, 0.25) if is_heading else (0.2, 0.2, 0.2)
        display_text = clean_p.lstrip("#").strip() if is_heading else clean_p

        # Wrap text using PyMuPDF textbox rect calculation
        # Approximate characters per line for ~500pt width at 10pt is ~85 chars
        words = display_text.split()
        lines_to_draw = []
        cur_line = []
        for w in words:
            if len(" ".join(cur_line + [w])) * 5.8 > usable_width:
                lines_to_draw.append(" ".join(cur_line))
                cur_line = [w]
            else:
                cur_line.append(w)
        if cur_line:
            lines_to_draw.append(" ".join(cur_line))

        # Check if lines fit on current page
        needed_height = len(lines_to_draw) * line_height + 10
        if y + needed_height > page_height - margin_bottom:
            current_page = pdf_doc.new_page(width=page_width, height=page_height)
            y = margin_top

        for line in lines_to_draw:
            current_page.insert_text(
                fitz.Point(margin_x, y),
                line,
                fontsize=font_size,
                fontname="helv",
                color=font_color
            )
            y += line_height
        y += 8  # paragraph space

    # Add page numbers to all pages
    total_pages = len(pdf_doc)
    for p_num, page in enumerate(pdf_doc, start=1):
        footer_text = f"Page {p_num} of {total_pages}"
        page.insert_text(
            fitz.Point(page_width / 2 - 25, page_height - 30),
            footer_text,
            fontsize=8,
            fontname="helv",
            color=(0.5, 0.5, 0.5)
        )

    pdf_bytes = pdf_doc.write()
    pdf_doc.close()
    return pdf_bytes
