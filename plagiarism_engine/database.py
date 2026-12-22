"""Local database persistence module for VeriText AI using SQLite.

Manages:
- Reference Document Library (with SHA-256 deduplication and search)
- Analysis History (structured reports, metrics, timestamps)
- Configuration Settings and Privacy Controls
"""

import json
import os
import sqlite3
from typing import List, Dict, Any, Optional, Tuple
from plagiarism_engine.file_extraction import compute_sha256

DEFAULT_DB_FILE = os.environ.get("VERITEXT_DB_PATH", "veritext.db")


def get_db_connection(db_path: str = DEFAULT_DB_FILE) -> sqlite3.Connection:
    """Create a database connection with dictionary row access."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str = DEFAULT_DB_FILE) -> None:
    """Initialize database tables and indexes."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()

    # Reference documents table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reference_library (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT,
            sha256 TEXT UNIQUE NOT NULL,
            text_content TEXT NOT NULL,
            word_count INTEGER DEFAULT 0,
            category TEXT DEFAULT 'General',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # Analysis history table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS analysis_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            submitted_title TEXT NOT NULL,
            submitted_sha256 TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            ref_count INTEGER DEFAULT 0,
            overall_lexical_similarity REAL DEFAULT 0.0,
            exact_matches_count INTEGER DEFAULT 0,
            high_sim_count INTEGER DEFAULT 0,
            paraphrase_risk_count INTEGER DEFAULT 0,
            citation_concerns_count INTEGER DEFAULT 0,
            summary_json TEXT,
            report_json TEXT
        );
    """)

    # Key-value settings table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS app_settings (
            key TEXT PRIMARY KEY,
            value TEXT
        );
    """)

    # Initialize default settings if not present
    cursor.execute("INSERT OR IGNORE INTO app_settings (key, value) VALUES ('history_persistence', 'true')")
    cursor.execute("INSERT OR IGNORE INTO app_settings (key, value) VALUES ('semantic_enabled', 'true')")

    conn.commit()
    conn.close()


# Reference Library Operations

def add_reference(
    title: str,
    text_content: str,
    author: str = "Unknown",
    category: str = "Academic",
    db_path: str = DEFAULT_DB_FILE
) -> Tuple[bool, str, Optional[int]]:
    """Add a reference document into the local library with SHA-256 deduplication."""
    clean_text = text_content.strip()
    if not clean_text:
        return False, "Reference document text is empty.", None

    sha256 = compute_sha256(clean_text.encode("utf-8"))
    word_count = len(clean_text.split())

    conn = get_db_connection(db_path)
    cursor = conn.cursor()

    # Check for existing document by hash
    cursor.execute("SELECT id, title FROM reference_library WHERE sha256 = ?", (sha256,))
    existing = cursor.fetchone()
    if existing:
        conn.close()
        return False, f"Duplicate reference detected: Matches '{existing['title']}' (ID: {existing['id']}).", existing["id"]

    try:
        cursor.execute("""
            INSERT INTO reference_library (title, author, sha256, text_content, word_count, category)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (title.strip(), author.strip(), sha256, clean_text, word_count, category))
        new_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return True, "Reference document saved successfully.", new_id
    except Exception as e:
        conn.close()
        return False, f"Database error adding reference: {str(e)}", None


def get_all_references(db_path: str = DEFAULT_DB_FILE) -> List[Dict[str, Any]]:
    """Fetch all saved reference documents (metadata and preview)."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, title, author, sha256, word_count, category, created_at,
               SUBSTR(text_content, 1, 200) as snippet, text_content
        FROM reference_library
        ORDER BY created_at DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def search_references(query: str, db_path: str = DEFAULT_DB_FILE) -> List[Dict[str, Any]]:
    """Search reference library by title, author, or content snippet."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    wildcard = f"%{query.strip()}%"
    cursor.execute("""
        SELECT id, title, author, sha256, word_count, category, created_at,
               SUBSTR(text_content, 1, 200) as snippet, text_content
        FROM reference_library
        WHERE title LIKE ? OR author LIKE ? OR text_content LIKE ?
        ORDER BY created_at DESC
    """, (wildcard, wildcard, wildcard))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_reference_by_id(ref_id: int, db_path: str = DEFAULT_DB_FILE) -> Optional[Dict[str, Any]]:
    """Retrieve full reference document by ID."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM reference_library WHERE id = ?", (ref_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def delete_reference(ref_id: int, db_path: str = DEFAULT_DB_FILE) -> bool:
    """Delete reference document from library."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM reference_library WHERE id = ?", (ref_id,))
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0


# Analysis History Operations

def save_analysis_history(
    submitted_title: str,
    submitted_sha256: str,
    ref_count: int,
    overall_lexical_similarity: float,
    exact_matches_count: int,
    high_sim_count: int,
    paraphrase_risk_count: int,
    citation_concerns_count: int,
    summary_dict: Dict[str, Any],
    report_dict: Dict[str, Any],
    db_path: str = DEFAULT_DB_FILE
) -> Optional[int]:
    """Persist an executed analysis into history if persistence is enabled."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()

    # Check persistence setting
    cursor.execute("SELECT value FROM app_settings WHERE key = 'history_persistence'")
    setting = cursor.fetchone()
    if setting and setting["value"].lower() == "false":
        conn.close()
        return None

    try:
        cursor.execute("""
            INSERT INTO analysis_history (
                submitted_title, submitted_sha256, ref_count,
                overall_lexical_similarity, exact_matches_count,
                high_sim_count, paraphrase_risk_count, citation_concerns_count,
                summary_json, report_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            submitted_title, submitted_sha256, ref_count,
            overall_lexical_similarity, exact_matches_count,
            high_sim_count, paraphrase_risk_count, citation_concerns_count,
            json.dumps(summary_dict), json.dumps(report_dict)
        ))
        new_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return new_id
    except Exception:
        conn.close()
        return None


def get_analysis_history(limit: int = 50, db_path: str = DEFAULT_DB_FILE) -> List[Dict[str, Any]]:
    """Fetch recent analysis runs."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, submitted_title, submitted_sha256, created_at, ref_count,
               overall_lexical_similarity, exact_matches_count,
               high_sim_count, paraphrase_risk_count, citation_concerns_count
        FROM analysis_history
        ORDER BY created_at DESC
        LIMIT ?
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_analysis_by_id(analysis_id: int, db_path: str = DEFAULT_DB_FILE) -> Optional[Dict[str, Any]]:
    """Retrieve complete report data for an analysis run."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM analysis_history WHERE id = ?", (analysis_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    data = dict(row)
    data["summary_dict"] = json.loads(data.get("summary_json") or "{}")
    data["report_dict"] = json.loads(data.get("report_json") or "{}")
    return data


def delete_analysis_by_id(analysis_id: int, db_path: str = DEFAULT_DB_FILE) -> bool:
    """Delete an analysis entry."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM analysis_history WHERE id = ?", (analysis_id,))
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0


def clear_all_history(db_path: str = DEFAULT_DB_FILE) -> bool:
    """Purge all analysis history entries."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM analysis_history")
    conn.commit()
    conn.close()
    return True


# Settings Operations

def get_setting(key: str, default: str = "", db_path: str = DEFAULT_DB_FILE) -> str:
    """Retrieve an application setting."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM app_settings WHERE key = ?", (key,))
    row = cursor.fetchone()
    conn.close()
    return row["value"] if row else default


def set_setting(key: str, value: str, db_path: str = DEFAULT_DB_FILE) -> None:
    """Set an application setting."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO app_settings (key, value) VALUES (?, ?)", (key, value))
    conn.commit()
    conn.close()
