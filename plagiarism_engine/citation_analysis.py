"""Citation-aware similarity and attribution analysis module for VeriText AI.

Features:
- Regex-based recognition of academic citation patterns:
  - Author-year styles: (Smith, 2021), (Smith et al., 2019), Smith (2020)
  - Numbered reference styles: [1], [1, 2], [3-6], (1)
  - Standard DOI and URL indicators
- Quotation detection: standard ("..."), smart (“...”), and single quotes
- Contextual citation-proximity analysis (flags matching text lacking nearby citations)
- Transparent reporting of heuristic limitations
"""

import re
from typing import List, Dict, Any, Tuple

# Regex patterns for academic citations
# Author-Year e.g. (Smith, 2020), (Smith & Jones, 2019), (Smith et al., 2021), (Johnson, 1999a)
PATTERN_AUTHOR_YEAR_PAREN = re.compile(
    r"\(\s*[A-Z][a-zA-Z'\-]*(?:\s+et\s+al\.?|\s+(?:and|&)\s+[A-Z][a-zA-Z'\-]+)?,\s*(?:19|20)\d{2}[a-z]?\s*\)"
)

# Narrative citation e.g. "Smith (2020)", "Miller et al. (2019)"
PATTERN_AUTHOR_YEAR_NARRATIVE = re.compile(
    r"\b[A-Z][a-zA-Z'\-]*(?:\s+et\s+al\.?|\s+(?:and|&)\s+[A-Z][a-zA-Z'\-]+)?\s+\((?:19|20)\d{2}[a-z]?\)"
)

# Bracketed / IEEE / numbered citations e.g. [1], [1, 2], [3-5], [12, 14, 18]
PATTERN_BRACKETED_NUMBER = re.compile(
    r"\[\s*\d+(?:\s*[,-]\s*\d+)*\s*\]"
)

# Quoted text patterns
PATTERN_QUOTED = re.compile(
    r'(?:["\u201c][^"\u201d]{4,}["\u201d])|(?:\'[^\']{4,}\')'
)

# DOI or web citation indicator
PATTERN_DOI_URL = re.compile(
    r"(?:10\.\d{4,9}/[-._;()/:A-Za-z0-9]+)|(?:https?://[^\s]+)"
)


def detect_citations_in_sentence(text: str) -> Dict[str, Any]:
    """Scan a sentence for citation markers and quotations."""
    if not text:
        return {
            "has_citation": False,
            "has_quote": False,
            "citation_matches": [],
            "quote_matches": [],
            "citation_types": []
        }

    citations = []
    types = []

    # Check author-year parenthetical
    ay_paren = PATTERN_AUTHOR_YEAR_PAREN.findall(text)
    if ay_paren:
        citations.extend(ay_paren)
        types.append("Author-Year (Parenthetical)")

    # Check author-year narrative
    ay_narr = PATTERN_AUTHOR_YEAR_NARRATIVE.findall(text)
    if ay_narr:
        citations.extend(ay_narr)
        types.append("Author-Year (Narrative)")

    # Check numbered
    numbered = PATTERN_BRACKETED_NUMBER.findall(text)
    if numbered:
        citations.extend(numbered)
        types.append("Numbered / Bracketed [n]")

    # Check DOI / URL
    doi_urls = PATTERN_DOI_URL.findall(text)
    if doi_urls:
        citations.extend(doi_urls)
        types.append("DOI / URL")

    # Check quotes
    quotes = PATTERN_QUOTED.findall(text)

    has_citation = len(citations) > 0
    has_quote = len(quotes) > 0

    return {
        "has_citation": has_citation,
        "has_quote": has_quote,
        "citation_matches": list(set(citations)),
        "quote_matches": quotes,
        "citation_types": list(set(types))
    }


def analyze_citation_context(
    sentences: List[Dict[str, Any]],
    proximity_window: int = 1
) -> List[Dict[str, Any]]:
    """Analyze citations for each sentence, including proximity to adjacent sentences.

    proximity_window = 1 means sentence i, i-1, or i+1 having a citation satisfies nearby attribution.
    """
    total = len(sentences)
    # First pass: identify direct citations in each sentence
    sentence_citations = []
    for s in sentences:
        text = s.get("original_text", "")
        cit_info = detect_citations_in_sentence(text)
        sentence_citations.append(cit_info)

    # Second pass: check adjacency
    results = []
    for i in range(total):
        current = sentence_citations[i]
        has_direct = current["has_citation"]
        has_quote = current["has_quote"]

        # Check neighbor window
        start = max(0, i - proximity_window)
        end = min(total, i + proximity_window + 1)
        nearby_citations = []
        for j in range(start, end):
            if sentence_citations[j]["has_citation"]:
                nearby_citations.extend(sentence_citations[j]["citation_matches"])

        has_nearby = len(nearby_citations) > 0

        results.append({
            "sentence_index": i,
            "has_direct_citation": has_direct,
            "has_nearby_citation": has_nearby,
            "has_quote": has_quote,
            "citation_matches": current["citation_matches"],
            "nearby_citation_matches": list(set(nearby_citations)),
            "citation_types": current["citation_types"]
        })

    return results


# ── Reference List Extraction & Cross-Reference Review ──────────────────────────

PATTERN_REF_HEADER = re.compile(
    r"(?i)(?:^|\n)\s*(#{1,3}\s*)?(references|bibliography|works\s+cited|literature\s+cited)\s*[:\n]",
    re.MULTILINE
)

PATTERN_NUMBERED_ENTRY = re.compile(
    r"(?:^|\n)\s*\[?(\d+)\]?[\.\s\-]+(?=[A-Z])",
    re.MULTILINE
)

PATTERN_YEAR = re.compile(r"\b(19\d{2}|20\d{2})[a-z]?\b")


def extract_reference_section(full_text: str) -> Dict[str, Any]:
    """Detect and separate the reference list / bibliography from document body.
    
    Returns:
        Dict with 'has_reference_section', 'body_text', 'references_text', 'header_found'
    """
    if not full_text:
        return {
            "has_reference_section": False,
            "body_text": "",
            "references_text": "",
            "header_found": None
        }

    matches = list(PATTERN_REF_HEADER.finditer(full_text))
    if matches:
        last_match = matches[-1]
        split_pos = last_match.start()
        header_text = last_match.group(2).strip()
        body = full_text[:split_pos].strip()
        refs = full_text[last_match.end():].strip()
        return {
            "has_reference_section": True,
            "body_text": body,
            "references_text": refs,
            "header_found": header_text
        }

    # Fallback heuristic: check if the document ends with numbered references [1] ... [2] ...
    numbered_matches = list(PATTERN_NUMBERED_ENTRY.finditer(full_text))
    if len(numbered_matches) >= 3:
        # Check if they are clustered towards the end of the text
        first_num = numbered_matches[0]
        if first_num.start() > len(full_text) * 0.4:
            body = full_text[:first_num.start()].strip()
            refs = full_text[first_num.start():].strip()
            return {
                "has_reference_section": True,
                "body_text": body,
                "references_text": refs,
                "header_found": "Inferred Numbered References"
            }

    return {
        "has_reference_section": False,
        "body_text": full_text,
        "references_text": "",
        "header_found": None
    }


def parse_reference_entries(references_text: str) -> List[Dict[str, Any]]:
    """Parse raw references section into individual structured bibliographic entries."""
    if not references_text or not references_text.strip():
        return []

    lines = references_text.strip().split("\n")
    entries_raw = []
    current_entry = []

    # Heuristic: split by numbered marks, bullet points, or double newlines
    for line in lines:
        stripped = line.strip()
        if not stripped:
            if current_entry:
                entries_raw.append(" ".join(current_entry))
                current_entry = []
            continue

        # Check for numbered start: [1] or 1.
        is_new_entry = bool(re.match(r"^(\[\d+\]|\d+\.|\*|-)\s+", stripped))
        if is_new_entry and current_entry:
            entries_raw.append(" ".join(current_entry))
            current_entry = [stripped]
        else:
            current_entry.append(stripped)

    if current_entry:
        entries_raw.append(" ".join(current_entry))

    # If entries_raw is too small (e.g. single paragraphs), split by double-newline or semicolon
    if len(entries_raw) <= 1 and "\n\n" in references_text:
        entries_raw = [e.strip() for e in references_text.split("\n\n") if e.strip()]

    structured = []
    for idx, raw in enumerate(entries_raw, start=1):
        if len(raw) < 10:
            continue

        # Check year
        year_match = PATTERN_YEAR.search(raw)
        year = year_match.group(1) if year_match else None

        # Check DOI / URL
        has_doi_url = bool(PATTERN_DOI_URL.search(raw))

        # Check numbered prefix
        num_match = re.match(r"^\[?(\d+)\]?", raw)
        entry_num = int(num_match.group(1)) if num_match else idx

        # Extract leading author candidate (words before year or comma)
        author_hint = ""
        if year_match:
            prefix = raw[:year_match.start()].strip(" ([,.")
            author_hint = prefix.split(",")[0].strip() if prefix else ""
        else:
            parts = raw.split(",")
            author_hint = parts[0].strip() if parts else ""

        # Flag incomplete entries
        inconsistencies = []
        if not year and not has_doi_url:
            inconsistencies.append("Missing publication year or digital identifier")
        if len(raw.split()) < 5:
            inconsistencies.append("Entry appears suspiciously short or incomplete")

        # Determine style hint
        style_hint = "Unspecified"
        if raw.startswith("[") and "]" in raw[:6]:
            style_hint = "IEEE / Numbered"
        elif "(" in raw and ")" in raw and year:
            style_hint = "APA / Author-Date"
        elif '"' in raw or '“' in raw:
            style_hint = "MLA / Chicago Style"

        structured.append({
            "index": entry_num,
            "raw_text": raw,
            "year": year,
            "author_hint": author_hint,
            "has_doi_url": has_doi_url,
            "style_hint": style_hint,
            "inconsistencies": inconsistencies,
            "is_incomplete": len(inconsistencies) > 0
        })

    return structured


def perform_citation_and_reference_review(full_text: str) -> Dict[str, Any]:
    """Execute complete end-to-end citation & reference consistency review.
    
    1. Extracts body and references sections.
    2. Identifies in-text citation markers and their formats.
    3. Parses reference list entries and checks for missing / incomplete information.
    4. Cross-references in-text citations against the reference entries.
    5. Identifies dominant citation style and expresses uncertainty if mixed.
    """
    ref_sec = extract_reference_section(full_text)
    body_text = ref_sec["body_text"]
    refs_text = ref_sec["references_text"]

    # In-text citation detection
    raw_sentences = re.split(r'(?<=[.!?])\s+', body_text)
    in_text_citations = []
    in_text_types = set()

    for s in raw_sentences:
        det = detect_citations_in_sentence(s)
        if det["has_citation"]:
            in_text_citations.extend(det["citation_matches"])
            in_text_types.update(det["citation_types"])

    unique_in_text = list(dict.fromkeys(in_text_citations))
    entries = parse_reference_entries(refs_text) if ref_sec["has_reference_section"] else []

    # Cross-referencing
    missing_from_references = []
    cited_entry_indices = set()
    cited_author_years = set()

    if entries:
        # Check in-text citations against entries
        for cit in unique_in_text:
            matched = False
            # If citation is numbered like [1], [2]
            num_m = re.findall(r"\d+", cit)
            if "[" in cit and num_m:
                for n_str in num_m:
                    n_val = int(n_str)
                    if any(e["index"] == n_val for e in entries):
                        matched = True
                        cited_entry_indices.add(n_val)
            else:
                # Author-year e.g. (Smith, 2021)
                y_m = PATTERN_YEAR.search(cit)
                words = re.findall(r"[A-Z][a-zA-Z]+", cit)
                if y_m and words:
                    cit_year = y_m.group(1)
                    cit_author = words[0].lower()
                    for e in entries:
                        e_text = e["raw_text"].lower()
                        if cit_author in e_text and (cit_year in e_text or not e.get("year")):
                            matched = True
                            cited_entry_indices.add(e["index"])
                            cited_author_years.add(cit)
                            break

            if not matched and not cit.startswith("http") and not cit.startswith("10."):
                missing_from_references.append(cit)

        # Detect uncited references
        uncited_references = [
            e for e in entries
            if e["index"] not in cited_entry_indices and
            not any(e.get("author_hint", "").lower() in cit.lower() for cit in unique_in_text if e.get("author_hint"))
        ]
    else:
        uncited_references = []
        if unique_in_text:
            missing_from_references = unique_in_text

    # Determine overall citation style and confidence
    style_counts = {}
    for t in in_text_types:
        style_counts[t] = style_counts.get(t, 0) + 1
    for e in entries:
        h = e.get("style_hint", "Unspecified")
        if h != "Unspecified":
            style_counts[h] = style_counts.get(h, 0) + 1

    detected_style = "Undetermined / No Citations"
    style_confidence = "Uncertain"
    style_notes = ""

    if "Numbered / Bracketed [n]" in in_text_types or any("IEEE" in e.get("style_hint", "") for e in entries):
        if "Author-Year (Parenthetical)" in in_text_types:
            detected_style = "Mixed (Numbered & Author-Year)"
            style_confidence = "Moderate"
            style_notes = "Document mixes bracketed numbers [n] with author-year citations."
        else:
            detected_style = "IEEE / Numbered Reference Style"
            style_confidence = "High" if len(unique_in_text) >= 2 else "Moderate"
    elif "Author-Year (Parenthetical)" in in_text_types or "Author-Year (Narrative)" in in_text_types:
        detected_style = "APA / Author-Date Citation Style"
        style_confidence = "High" if len(unique_in_text) >= 2 else "Moderate"
    elif entries:
        detected_style = "Custom or Inconsistent Reference List"
        style_confidence = "Uncertain"
        style_notes = "Citation style cannot be reliably identified from available patterns."

    return {
        "has_reference_section": ref_sec["has_reference_section"],
        "reference_header": ref_sec["header_found"],
        "total_in_text_citations": len(unique_in_text),
        "in_text_citations": unique_in_text,
        "total_reference_entries": len(entries),
        "reference_entries": entries,
        "missing_from_references": missing_from_references,
        "uncited_references": [e["raw_text"][:90] + "…" if len(e["raw_text"]) > 90 else e["raw_text"] for e in uncited_references],
        "incomplete_references": [e for e in entries if e["is_incomplete"]],
        "detected_style": detected_style,
        "style_confidence": style_confidence,
        "style_notes": style_notes
    }
