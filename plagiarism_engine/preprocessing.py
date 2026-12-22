"""Text preprocessing and segmentation module for VeriText AI.

Features:
- Unicode normalization (NFKC) and typographical normalization.
- Robust sentence segmentation handling common academic abbreviations (e.g., et al., Dr., Fig.).
- Word tokenization and case normalization.
- Preservation of original surface text for evidence reporting.
- Strict preservation of critical semantic tokens (negations like 'not', 'never').
"""

import re
import unicodedata
from typing import List, Dict, Any, Tuple

# Abbreviations that should not trigger sentence boundaries
COMMON_ABBREVIATIONS = {
    "dr", "mr", "mrs", "ms", "prof", "sr", "jr",
    "vs", "fig", "figs", "eq", "eqs", "vol", "no", "pp",
    "al", "et", "etc", "e.g", "i.e", "cf", "approx",
    "univ", "dept", "sec", "ref", "refs"
}

# Negation words that must never be stripped during stopword/token filtering
CRITICAL_NEGATIONS = {"not", "no", "nor", "neither", "never", "none", "without", "hardly", "scarcely", "barely"}

# Standard English stopwords (excluding critical negations)
STANDARD_STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if", "then", "else", "when", "at",
    "from", "by", "for", "with", "about", "against", "between", "into", "through",
    "during", "before", "after", "above", "below", "to", "of", "up", "down", "in",
    "out", "on", "off", "over", "under", "again", "further", "once", "here",
    "there", "all", "any", "both", "each", "few", "more", "most", "other",
    "some", "such", "only", "own", "same", "so", "than", "too", "very", "s",
    "t", "can", "will", "just", "don", "should", "now", "d", "ll", "m", "o",
    "re", "ve", "y", "is", "am", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "having", "do", "does", "did", "doing"
} - CRITICAL_NEGATIONS


def normalize_unicode(text: str) -> str:
    """Normalize unicode characters, normalize smart quotes, dashes, and whitespace."""
    if not text:
        return ""
    # NFKC normal form
    normalized = unicodedata.normalize("NFKC", text)
    # Replace smart quotes & special punctuation
    replacements = {
        "\u2018": "'", "\u2019": "'",
        "\u201c": '"', "\u201d": '"',
        "\u2014": " -- ", "\u2013": " - ",
        "\u00a0": " ", "\ufeff": ""
    }
    for orig, repl in replacements.items():
        normalized = normalized.replace(orig, repl)
    # Normalize multiple whitespace to single space, except paragraph newlines
    normalized = re.sub(r"[ \t]+", " ", normalized)
    normalized = re.sub(r"\r\n|\r", "\n", normalized)
    return normalized.strip()


def segment_sentences(text: str) -> List[Dict[str, Any]]:
    """Segment text into sentences with metadata (start/end positions, original & clean text).

    Handles periods in abbreviations, decimals, and URLs to avoid false sentence breaks.
    """
    clean_text = normalize_unicode(text)
    if not clean_text:
        return []

    # Regex heuristic for candidate sentence endings: (. | ! | ?)+ followed by whitespace/newline or quote
    # We step through matches and verify against abbreviations and numbers.
    pattern = re.compile(r"([.!?]+)([\"'\u2019\u201d]?)(?=\s+[\"'\u2018\u201c]?[A-Z0-9]|\s*\n|\s*$)")

    sentences: List[Dict[str, Any]] = []
    start_idx = 0
    raw_len = len(clean_text)

    for match in pattern.finditer(clean_text):
        end_idx = match.end()
        # Check if the punctuation is immediately preceded by an abbreviation
        # e.g., 'Dr.' or 'et al.' (not separated by numbers or parentheses)
        preceding_text = clean_text[:match.start()]
        word_match = re.search(r"([a-zA-Z]+)$", preceding_text)
        if word_match:
            word = word_match.group(1).lower()
            if word in COMMON_ABBREVIATIONS or (len(word) == 1 and preceding_text[-1].isupper()):
                continue

        candidate = clean_text[start_idx:end_idx].strip()
        if candidate:
            clean_candidate = candidate.strip()
            # Tokenize and normalize for matching
            norm_tokens = tokenize_words(clean_candidate, lowercase=True, remove_stopwords=False)
            norm_str = " ".join(norm_tokens)
            sentences.append({
                "index": len(sentences),
                "original_text": clean_candidate,
                "normalized_text": norm_str,
                "word_count": len(norm_tokens),
                "char_length": len(clean_candidate),
                "start_char": start_idx,
                "end_char": end_idx
            })
            start_idx = match.end()

    # Trailing remainder
    if start_idx < raw_len:
        remainder = clean_text[start_idx:].strip()
        if remainder:
            norm_tokens = tokenize_words(remainder, lowercase=True, remove_stopwords=False)
            norm_str = " ".join(norm_tokens)
            sentences.append({
                "index": len(sentences),
                "original_text": remainder,
                "normalized_text": norm_str,
                "word_count": len(norm_tokens),
                "char_length": len(remainder),
                "start_char": start_idx,
                "end_char": raw_len
            })

    return sentences


def tokenize_words(text: str, lowercase: bool = True, remove_stopwords: bool = False) -> List[str]:
    """Tokenize text into alphanumeric words, preserving Unicode characters and negations."""
    if not text:
        return []
    target = text.lower() if lowercase else text
    # Extract Unicode words including hyphenated words
    tokens = re.findall(r"\b[^\W_]+(?:-[^\W_]+)*\b", target, re.UNICODE)

    if remove_stopwords:
        tokens = [t for t in tokens if t not in STANDARD_STOPWORDS or t in CRITICAL_NEGATIONS]

    return tokens


def validate_text(text: str, min_words: int = 3) -> Tuple[bool, str]:
    """Validate document text for processing."""
    if not text or not text.strip():
        return False, "Document text is empty."
    words = tokenize_words(text, lowercase=True, remove_stopwords=False)
    if len(words) < min_words:
        return False, f"Document contains only {len(words)} word(s). Minimum required is {min_words}."
    return True, "Valid text."
