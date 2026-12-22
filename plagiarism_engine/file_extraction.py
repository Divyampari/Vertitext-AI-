"""File extraction module for VeriText AI.

Supports safe text extraction from:
- Plain text (.txt, .md, .csv)
- PDF (.pdf) via PyMuPDF with scanned document / OCR detection
- Microsoft Word (.docx) via python-docx including tables

Computes SHA-256 fingerprint for document integrity and duplicate detection.
"""

import hashlib
import io
import os
from typing import Dict, Any, Tuple, Optional

# Max allowable file size: 20 MB default
DEFAULT_MAX_FILE_SIZE_BYTES = 20 * 1024 * 1024


def compute_sha256(content_bytes: bytes) -> str:
    """Compute SHA-256 hash fingerprint of file bytes."""
    hasher = hashlib.sha256()
    hasher.update(content_bytes)
    return hasher.hexdigest()


def extract_from_txt(file_bytes: bytes, filename: str = "document.txt") -> Dict[str, Any]:
    """Extract text from plain text or markdown files."""
    try:
        text = file_bytes.decode("utf-8")
    except UnicodeDecodeError:
        # Fallback to latin-1
        try:
            text = file_bytes.decode("latin-1")
        except Exception as e:
            return {
                "success": False,
                "text": "",
                "filename": filename,
                "error": f"Failed to decode text file: {str(e)}",
                "warnings": ["Encoding could not be parsed as UTF-8 or Latin-1."],
                "is_scanned": False
            }

    return {
        "success": True,
        "text": text,
        "filename": filename,
        "error": None,
        "warnings": [],
        "is_scanned": False
    }


def extract_from_pdf(file_bytes: bytes, filename: str = "document.pdf") -> Dict[str, Any]:
    """Extract text from PDF file using PyMuPDF (fitz).

    Detects if the PDF has pages but no extractable text (scanned PDF requiring OCR).
    """
    try:
        import fitz  # PyMuPDF
    except ImportError:
        return {
            "success": False,
            "text": "",
            "filename": filename,
            "error": "PyMuPDF (fitz) is not installed. PDF extraction unavailable.",
            "warnings": ["PyMuPDF library missing."],
            "is_scanned": False
        }

    warnings = []
    extracted_pages = []
    page_count = 0

    try:
        with fitz.open(stream=file_bytes, filetype="pdf") as doc:
            page_count = len(doc)
            if page_count == 0:
                return {
                    "success": False,
                    "text": "",
                    "filename": filename,
                    "error": "PDF file contains no pages.",
                    "warnings": ["Empty PDF document."],
                    "is_scanned": False
                }

            for page_idx in range(page_count):
                page = doc[page_idx]
                page_text = page.get_text("text")
                if page_text and page_text.strip():
                    extracted_pages.append(page_text.strip())

        full_text = "\n\n".join(extracted_pages).strip()

        # Check for scanned PDF
        is_scanned = False
        if page_count > 0 and len(full_text.split()) < 10:
            is_scanned = True
            warnings.append(
                f"Document has {page_count} page(s) but negligible extractable text ({len(full_text)} characters). "
                "This document appears to be a scanned image or non-searchable PDF. "
                "Optical Character Recognition (OCR) is required to extract readable text."
            )

        return {
            "success": True if not is_scanned or len(full_text) > 0 else False,
            "text": full_text,
            "filename": filename,
            "page_count": page_count,
            "error": "Scanned PDF: no text extractable without OCR." if (is_scanned and not full_text) else None,
            "warnings": warnings,
            "is_scanned": is_scanned
        }

    except Exception as e:
        return {
            "success": False,
            "text": "",
            "filename": filename,
            "page_count": page_count,
            "error": f"PDF parsing error: {str(e)}",
            "warnings": [f"Could not read PDF structure: {str(e)}"],
            "is_scanned": False
        }


def extract_from_docx(file_bytes: bytes, filename: str = "document.docx") -> Dict[str, Any]:
    """Extract text from Word DOCX file using python-docx.

    Safely extracts paragraphs and table contents. Does not execute macros.
    """
    try:
        import docx
    except ImportError:
        return {
            "success": False,
            "text": "",
            "filename": filename,
            "error": "python-docx is not installed. DOCX extraction unavailable.",
            "warnings": ["python-docx library missing."],
            "is_scanned": False
        }

    try:
        doc_stream = io.BytesIO(file_bytes)
        doc = docx.Document(doc_stream)
        elements = []

        # Extract paragraphs
        for p in doc.paragraphs:
            if p.text and p.text.strip():
                elements.append(p.text.strip())

        # Extract table contents
        for table in doc.tables:
            for row in table.rows:
                row_texts = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_texts:
                    elements.append(" | ".join(row_texts))

        full_text = "\n\n".join(elements).strip()
        warnings = []
        if not full_text:
            warnings.append("DOCX document was parsed successfully but contains no readable paragraphs or table text.")

        return {
            "success": True if full_text else False,
            "text": full_text,
            "filename": filename,
            "error": "DOCX file is empty." if not full_text else None,
            "warnings": warnings,
            "is_scanned": False
        }
    except Exception as e:
        return {
            "success": False,
            "text": "",
            "filename": filename,
            "error": f"DOCX parsing error: {str(e)}",
            "warnings": [f"Error extracting DOCX: {str(e)}"],
            "is_scanned": False
        }


def extract_document(
    file_bytes: bytes,
    filename: str,
    max_size_bytes: int = DEFAULT_MAX_FILE_SIZE_BYTES
) -> Dict[str, Any]:
    """Unified file extraction function for VeriText AI.

    Validates file size, file extension, and routes to appropriate parser.
    """
    if len(file_bytes) > max_size_bytes:
        max_mb = max_size_bytes / (1024 * 1024)
        return {
            "success": False,
            "text": "",
            "filename": filename,
            "sha256": compute_sha256(file_bytes),
            "file_size": len(file_bytes),
            "error": f"File size ({len(file_bytes) / (1024*1024):.2f} MB) exceeds maximum allowed limit ({max_mb:.0f} MB).",
            "warnings": ["Upload rejected due to file size threshold."],
            "is_scanned": False
        }

    ext = os.path.splitext(filename)[1].lower()
    sha256 = compute_sha256(file_bytes)

    if ext in [".txt", ".md", ".csv", ".text"]:
        res = extract_from_txt(file_bytes, filename)
    elif ext == ".pdf":
        res = extract_from_pdf(file_bytes, filename)
    elif ext == ".docx":
        res = extract_from_docx(file_bytes, filename)
    elif ext == ".doc":
        res = {
            "success": False,
            "text": "",
            "filename": filename,
            "error": "Legacy binary .doc format is not supported. Please convert to modern .docx or .pdf.",
            "warnings": ["Unsupported legacy format."],
            "is_scanned": False
        }
    else:
        res = {
            "success": False,
            "text": "",
            "filename": filename,
            "error": f"Unsupported file extension '{ext}'. Supported formats: .txt, .pdf, .docx",
            "warnings": [f"Unrecognized file type '{ext}'."],
            "is_scanned": False
        }

    res["sha256"] = sha256
    res["file_size"] = len(file_bytes)
    return res
