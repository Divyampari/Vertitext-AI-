"""Report generation and export module for VeriText AI.

Exports:
- CSV tabular data
- JSON structured data
- Standalone self-contained HTML reports with modern academic styling
"""

import json
from typing import List, Dict, Any
import pandas as pd


def generate_matches_dataframe(analysis_report: Dict[str, Any]) -> pd.DataFrame:
    """Transform sentence-level analysis results into a structured Pandas DataFrame."""
    rows = []
    sentence_matches = analysis_report.get("sentence_matches", [])

    for item in sentence_matches:
        sub_orig = item.get("submitted_original", "")
        lex_sim = item.get("lexical_similarity", 0.0)
        sem_sim = item.get("semantic_similarity")
        match_cat = item.get("classification", "Unmatched")
        ref_title = item.get("best_ref_title", "None")
        ref_orig = item.get("best_ref_original", "")
        flags = [f["rule_name"] for f in item.get("flags", [])]
        has_cit = item.get("has_nearby_citation", False)
        resolution = item.get("resolution", "Needs Review" if match_cat != "Unmatched" else "Clear")

        rows.append({
            "Sentence #": item.get("submitted_index", 0) + 1,
            "Submitted Passage": sub_orig,
            "Lexical Sim (%)": round(lex_sim * 100, 1),
            "Semantic Sim (%)": round(sem_sim * 100, 1) if sem_sim is not None else "N/A",
            "Classification": match_cat,
            "Matched Reference": ref_title,
            "Reference Passage": ref_orig,
            "Cited Nearby": "Yes" if has_cit else "No",
            "Flags & Advisories": "; ".join(flags) if flags else "None",
            "Review Status": resolution
        })

    return pd.DataFrame(rows)


def export_report_csv(df: pd.DataFrame) -> str:
    """Export DataFrame as CSV string."""
    return df.to_csv(index=False)


def export_report_json(analysis_report: Dict[str, Any]) -> str:
    """Export complete analysis structure as formatted JSON string."""
    return json.dumps(analysis_report, indent=2, default=str)


def export_report_html(analysis_report: Dict[str, Any]) -> str:
    """Generate a self-contained, beautifully styled HTML academic report."""
    summary = analysis_report.get("summary", {})
    sub_title = summary.get("submitted_title", "Document")
    timestamp = summary.get("timestamp", "N/A")
    ref_count = summary.get("reference_count", 0)
    total_sentences = summary.get("total_sentences", 0)
    exact_matches = summary.get("exact_matches", 0)
    high_sim = summary.get("high_similarity_matches", 0)
    paraphrase_risks = summary.get("paraphrase_risks", 0)
    citation_concerns = summary.get("citation_concerns", 0)
    lexical_peak = summary.get("overall_lexical_similarity", 0.0)

    rows_html = ""
    for item in analysis_report.get("sentence_matches", []):
        sub_text = item.get("submitted_original", "")
        ref_title = item.get("best_ref_title", "None")
        ref_text = item.get("best_ref_original", "—")
        lex_score = f"{item.get('lexical_similarity', 0.0)*100:.1f}%"
        sem_score = f"{item.get('semantic_similarity', 0.0)*100:.1f}%" if item.get('semantic_similarity') is not None else "N/A"
        cat = item.get("classification", "Unmatched")

        # Badge color class
        badge_cls = "badge-unmatched"
        if cat == "Exact match":
            badge_cls = "badge-exact"
        elif cat == "High similarity":
            badge_cls = "badge-high"
        elif cat == "Moderate similarity":
            badge_cls = "badge-mod"
        elif cat == "Possible paraphrase":
            badge_cls = "badge-para"

        flags_text = "<br>".join([f"• <strong>{f['rule_name']}:</strong> {f['suggested_action']}" for f in item.get("flags", [])]) or "Clear"

        rows_html += f"""
        <tr>
            <td style="text-align:center; font-weight:bold;">{item.get('submitted_index', 0)+1}</td>
            <td style="font-size:0.92rem; line-height:1.4;">{sub_text}</td>
            <td style="text-align:center;"><span class="badge {badge_cls}">{cat}</span></td>
            <td style="text-align:center;">{lex_score}</td>
            <td style="text-align:center;">{sem_score}</td>
            <td style="font-size:0.88rem;"><strong>{ref_title}</strong><br><span style="color:#64748b;">{ref_text}</span></td>
            <td style="font-size:0.84rem; color:#475569;">{flags_text}</td>
        </tr>
        """

    # Build Online Search Findings Section if available
    online_results = analysis_report.get("online_results", {})
    web_matches = online_results.get("web_matches", [])
    pdf_candidates = online_results.get("pdf_candidates", [])

    online_html = ""
    if web_matches or pdf_candidates:
        all_online = web_matches + pdf_candidates
        online_rows = ""
        for idx, om in enumerate(all_online, 1):
            is_pdf = om.get("is_pdf", False)
            type_badge = '<span style="background:#e0e7ff; color:#3730a3; padding:2px 8px; border-radius:4px; font-size:0.75rem;">PDF</span>' if is_pdf else '<span style="background:#e2e8f0; color:#334155; padding:2px 8px; border-radius:4px; font-size:0.75rem;">Web</span>'
            ver_text = "Verified Match" if om.get("is_verified") else "Unverified Candidate"
            ver_color = "#22c55e" if om.get("is_verified") else "#94a3b8"
            score_text = f"{om.get('similarity_score', 0.0)*100:.1f}%" if om.get('similarity_score', 0) > 0 else "Candidate"
            
            online_rows += f"""
            <tr>
                <td style="text-align:center;">{idx}</td>
                <td>{type_badge} <strong><a href="{om.get('url', '#')}" target="_blank" rel="noopener noreferrer" style="color:#38bdf8; text-decoration:none;">{om.get('title', 'Unknown Source')}</a></strong><br><span style="font-size:0.78rem; color:#94a3b8;">{om.get('domain', '')}</span></td>
                <td><span style="font-size:0.82rem; color:{ver_color}; font-weight:600;">{ver_text}</span><br><span style="font-size:0.75rem; color:#94a3b8;">{om.get('match_type', '')}</span></td>
                <td style="text-align:center; font-weight:bold; color:#38bdf8;">{score_text}</td>
                <td style="font-size:0.82rem; color:#cbd5e1;">{om.get('snippet', '')[:160]}...</td>
            </tr>
            """

        online_html = f"""
        <h3 style="margin-top:30px; font-weight:700; color:#f1f5f9;">Online Sources &amp; PDF Candidates</h3>
        <p style="font-size:0.85rem; color:#94a3b8;">Public web pages and candidate documents retrieved via search engine.</p>
        <table>
            <thead>
                <tr>
                    <th style="width:40px;">#</th>
                    <th>Source Document &amp; URL</th>
                    <th style="width:140px;">Status &amp; Match Type</th>
                    <th style="width:90px; text-align:center;">Evidence</th>
                    <th>Excerpt / Snippet</th>
                </tr>
            </thead>
            <tbody>
                {online_rows}
            </tbody>
        </table>
        """

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>VeriText AI — Academic Similarity Report: {sub_title}</title>
    <style>
        :root {{
            --bg: #0f172a;
            --surface: #1e293b;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
            --primary: #6366f1;
            --accent: #06b6d4;
            --border: #334155;
            --danger: #ef4444;
            --warning: #f59e0b;
            --success: #10b981;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            background-color: #0b1120;
            color: #e2e8f0;
            margin: 0;
            padding: 30px;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: #131d31;
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 40px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.5);
        }}
        .header {{
            border-bottom: 2px solid var(--border);
            padding-bottom: 24px;
            margin-bottom: 30px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        .brand {{
            font-size: 1.8rem;
            font-weight: 800;
            background: linear-gradient(135deg, #818cf8, #06b6d4);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        .meta-text {{
            color: var(--text-muted);
            font-size: 0.9rem;
        }}
        .grid-cards {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 16px;
            margin-bottom: 35px;
        }}
        .card {{
            background: #1e293b;
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 18px;
            text-align: center;
        }}
        .card-num {{
            font-size: 2rem;
            font-weight: 700;
            margin: 8px 0;
        }}
        .card-label {{
            color: var(--text-muted);
            font-size: 0.82rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
            font-size: 0.9rem;
        }}
        th {{
            background: #1e293b;
            color: #94a3b8;
            padding: 12px 14px;
            border: 1px solid var(--border);
            text-align: left;
            font-size: 0.8rem;
            text-transform: uppercase;
        }}
        td {{
            padding: 14px;
            border: 1px solid var(--border);
            background: rgba(30, 41, 59, 0.4);
            vertical-align: top;
        }}
        tr:hover td {{
            background: rgba(30, 41, 59, 0.8);
        }}
        .badge {{
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 0.75rem;
            font-weight: 600;
            display: inline-block;
        }}
        .badge-exact {{ background: rgba(239,68,68,0.25); color: #f87171; border: 1px solid #ef4444; }}
        .badge-high {{ background: rgba(245,158,11,0.25); color: #fbbf24; border: 1px solid #f59e0b; }}
        .badge-para {{ background: rgba(168,85,247,0.25); color: #c084fc; border: 1px solid #a855f7; }}
        .badge-mod {{ background: rgba(59,130,246,0.25); color: #60a5fa; border: 1px solid #3b82f6; }}
        .badge-unmatched {{ background: rgba(100,116,139,0.2); color: #94a3b8; border: 1px solid #475569; }}
        .disclaimer {{
            margin-top: 40px;
            padding: 20px;
            background: rgba(30, 41, 59, 0.6);
            border-left: 4px solid var(--accent);
            border-radius: 6px;
            font-size: 0.85rem;
            color: #94a3b8;
            line-height: 1.6;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div>
                <div class="brand">VeriText AI</div>
                <div style="font-size:1.15rem; font-weight:600; margin-top:4px;">Academic Similarity & Integrity Report</div>
                <div class="meta-text">Target: <strong>{sub_title}</strong> | Generated: {timestamp}</div>
            </div>
            <div style="text-align:right;">
                <span style="font-size:0.85rem; background:#22c55e20; color:#4ade80; border:1px solid #22c55e40; padding:6px 12px; border-radius:20px;">
                    Offline Heuristic + Neural Engine
                </span>
            </div>
        </div>

        <div class="grid-cards">
            <div class="card">
                <div class="card-label">Peak Lexical Match</div>
                <div class="card-num" style="color: #38bdf8;">{lexical_peak*100:.1f}%</div>
                <div class="meta-text">TF-IDF N-Gram</div>
            </div>
            <div class="card">
                <div class="card-label">Exact Sentence Matches</div>
                <div class="card-num" style="color: #f87171;">{exact_matches}</div>
                <div class="meta-text">Verbatim sentences</div>
            </div>
            <div class="card">
                <div class="card-label">Paraphrase Risks</div>
                <div class="card-num" style="color: #c084fc;">{paraphrase_risks}</div>
                <div class="meta-text">Semantic overlap</div>
            </div>
            <div class="card">
                <div class="card-label">Citation Concerns</div>
                <div class="card-num" style="color: #fbbf24;">{citation_concerns}</div>
                <div class="meta-text">Missing nearby citations</div>
            </div>
            <div class="card">
                <div class="card-label">References Checked</div>
                <div class="card-num" style="color: #4ade80;">{ref_count}</div>
                <div class="meta-text">In scope</div>
            </div>
        </div>

        <h3 style="margin-top:30px; font-weight:700; color:#f1f5f9;">Sentence-by-Sentence Audit Matrix</h3>
        <table>
            <thead>
                <tr>
                    <th style="width:40px;">#</th>
                    <th>Submitted Passage</th>
                    <th style="width:120px; text-align:center;">Category</th>
                    <th style="width:80px; text-align:center;">Lexical</th>
                    <th style="width:80px; text-align:center;">Semantic</th>
                    <th>Matched Reference & Passage</th>
                    <th>Reasoning & Advisory</th>
                </tr>
            </thead>
            <tbody>
                {rows_html}
            </tbody>
        </table>

        {online_html}

        <div class="disclaimer">
            <strong>Academic Review Advisory:</strong> This report is produced by an algorithmic decision-support tool.
            Similarity scores represent mathematical lexical and semantic overlap with the supplied reference documents,
            not definitive proof of academic dishonesty. Proper citation practices, common domain terminology,
            and independent synthesis require human scholarly judgment.
        </div>
    </div>
</body>
</html>
"""
    return html
