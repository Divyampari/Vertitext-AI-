"""Page: Detailed Similarity & Originality Report

Structured in 8 clear, evidence-backed sections:
1. Overall Similarity Overview
2. Local Reference Matches
3. Online Source Matches
4. Public PDF Candidates
5. Matched Passages
6. Citation Review
7. Suggested Improvements
8. Limitations and Next Steps
"""

import streamlit as st
import pandas as pd
import json

from plagiarism_engine.ui_common import (
    apply_theme,
    render_brand_header,
    render_callout,
    render_empty_state,
    render_section_header,
    render_sidebar,
)
from plagiarism_engine.report_generator import (
    generate_matches_dataframe,
    export_report_csv,
    export_report_json,
    export_report_html,
)

apply_theme()
render_sidebar("report")
render_brand_header(
    page_title="Detailed Similarity Report",
    page_description="Evidence-backed analysis across local references, online sources, and citations",
)

# ── Guard: no report ──────────────────────────────────────────────────────────
report = st.session_state.get("current_report")

if not report:
    render_empty_state(
        icon="📄",
        title="No report loaded",
        description="Run a new similarity check first, or open a past report from My Reports.",
    )
    r1, r2, _ = st.columns([1, 1, 2])
    with r1:
        if st.button("🔍  New Similarity Check", type="primary"):
            st.switch_page("pages/1_New_Analysis.py")
    with r2:
        if st.button("🗂️  My Reports"):
            st.switch_page("pages/4_Analysis_History.py")
    st.stop()

summary          = report.get("summary", {})
sentence_matches = report.get("sentence_matches", [])
doc_similarity   = report.get("doc_similarity", {})
online_results   = report.get("online_results", {})
web_matches      = online_results.get("web_matches", [])
pdf_candidates   = online_results.get("pdf_candidates", [])

# ────────────────────────────────────────────────────────────────────────────
# SECTION 1 — Overall Similarity Overview
# ────────────────────────────────────────────────────────────────────────────
render_section_header(
    "1. 📊 Overall Similarity Overview",
    "Evidence-backed comparison metrics computed against selected references and public sources.",
)

sim_pct    = summary.get("overall_lexical_similarity", 0.0) * 100
exact      = summary.get("exact_matches", 0)
para       = summary.get("paraphrase_risks", 0)
cit        = summary.get("citation_concerns", 0)
ref_count  = summary.get("reference_count", 0)
total_sent = summary.get("total_sentences", 0)
online_cnt = online_results.get("summary", {}).get("total_sources_found", 0)
online_ver = online_results.get("summary", {}).get("verified_matches_count", 0)

if sim_pct >= 65:
    score_color = "#f87171"
    score_label = "Elevated similarity"
    score_msg   = "A large portion of your text closely matches local references. Inspect matching passages to ensure authentic paraphrase or quotation."
elif sim_pct >= 35:
    score_color = "#fbbf24"
    score_label = "Moderate similarity"
    score_msg   = "Selected passages show similarity with reference material. Verify citation and attribution context."
else:
    score_color = "#34d399"
    score_label = "Low similarity"
    score_msg   = "Your draft demonstrates high independence from the checked reference materials."

ov_c1, ov_c2, ov_c3, ov_c4, ov_c5 = st.columns(5)
with ov_c1:
    st.markdown(
        f"""
        <div class="vt-metric-card">
            <div class="vt-metric-label">📊 Local Similarity</div>
            <div class="vt-metric-value" style="color:{score_color};">{sim_pct:.1f}%</div>
            <div class="vt-metric-desc">{score_label}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with ov_c2:
    st.markdown(
        f"""
        <div class="vt-metric-card">
            <div class="vt-metric-label">🎯 Exact Matches</div>
            <div class="vt-metric-value" style="color:#f87171;">{exact}</div>
            <div class="vt-metric-desc">Verbatim matching sentences</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with ov_c3:
    st.markdown(
        f"""
        <div class="vt-metric-card">
            <div class="vt-metric-label">🔄 Paraphrase Risks</div>
            <div class="vt-metric-value" style="color:#c084fc;">{para}</div>
            <div class="vt-metric-desc">Semantic / structural overlap</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with ov_c4:
    st.markdown(
        f"""
        <div class="vt-metric-card">
            <div class="vt-metric-label">⚠️ Citation Concerns</div>
            <div class="vt-metric-value" style="color:#fbbf24;">{cit}</div>
            <div class="vt-metric-desc">Similar passages lacking citations</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with ov_c5:
    st.markdown(
        f"""
        <div class="vt-metric-card">
            <div class="vt-metric-label">🌐 Online Findings</div>
            <div class="vt-metric-value" style="color:#38bdf8;">{online_cnt}</div>
            <div class="vt-metric-desc">{online_ver} verified matches</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
render_callout(
    f"<strong>{score_label} ({sim_pct:.1f}%):</strong> {score_msg} "
    "A similarity score is not an automated verdict of plagiarism. Scholarly context and proper citation determine academic integrity.",
    kind="info",
)

st.markdown(
    f"""
    <div style="font-size:0.85rem; color:#94a3b8; margin-top:8px;">
        📄 <strong>Document:</strong> <span style="color:#f8fafc;">{summary.get('submitted_title', 'Untitled')}</span> &nbsp;|&nbsp;
        🕒 <strong>Analyzed:</strong> <span style="color:#f8fafc;">{summary.get('timestamp', '')[:16]}</span> &nbsp;|&nbsp;
        📝 <strong>Word Count:</strong> <span style="color:#f8fafc;">{summary.get('total_words', 0)} words</span> ({total_sent} sentences) &nbsp;|&nbsp;
        📚 <strong>References Checked:</strong> <span style="color:#f8fafc;">{ref_count} documents</span>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown("<hr style='border:none;border-top:1px solid #334155; margin:24px 0;'>", unsafe_allow_html=True)

# ────────────────────────────────────────────────────────────────────────────
# SECTION 2 — Local Reference Matches
# ────────────────────────────────────────────────────────────────────────────
render_section_header(
    "2. 📚 Local Reference Matches",
    "Similarity comparison with documents currently in your local Reference Library.",
)

ref_sims = doc_similarity.get("reference_similarities", [])
if ref_sims:
    ref_rows = []
    for r in ref_sims:
        # Count sentences matching this ref
        r_id = r.get("reference_id")
        matched_sents = sum(1 for s in sentence_matches if s.get("best_ref_id") == r_id and s.get("classification") != "Unmatched")
        sim_val = r.get("lexical_similarity", 0.0) * 100
        ref_rows.append({
            "Reference Title": r.get("title", "Untitled Reference"),
            "Lexical Overlap (%)": f"{sim_val:.1f}%",
            "Matched Sentences": matched_sents,
            "Reference Words": r.get("word_count", 0),
        })
    st.dataframe(pd.DataFrame(ref_rows), use_container_width=True, hide_index=True)
else:
    st.markdown(
        "<div class='vt-callout'>📚 No local reference comparison records were found for this report.</div>",
        unsafe_allow_html=True,
    )

st.markdown("<hr style='border:none;border-top:1px solid #334155; margin:24px 0;'>", unsafe_allow_html=True)

# ────────────────────────────────────────────────────────────────────────────
# SECTION 3 — Online Source Matches
# ────────────────────────────────────────────────────────────────────────────
render_section_header(
    "3. 🌐 Online Source Matches",
    "Publicly indexed web sources matching representative excerpts from your document via search engine.",
)

if not online_results.get("is_configured", False) and not online_results.get("api_key_present", False):
    render_callout(
        f"<strong>🌐 Online Source Check Status:</strong> {online_results.get('status_message', 'Not configured.')}<br>"
        "<em>To search publicly indexed web sources, configure <code>BRAVE_SEARCH_API_KEY</code> in your environment or <code>.streamlit/secrets.toml</code>.</em>",
        kind="info",
    )
elif not web_matches:
    st.markdown(
        "<div class='vt-callout-success'>✓ 🌐 No matching public web pages were found for the queried excerpts.</div>",
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        f"<p style='font-size:0.85rem; color:#94a3b8; margin-bottom:12px;'>"
        f"Found <strong style='color:#f8fafc;'>{len(web_matches)} public web source(s)</strong> matching distinctive document excerpts. "
        f"Click any source title to open the page in a new tab."
        f"</p>",
        unsafe_allow_html=True,
    )
    for idx, wm in enumerate(web_matches, 1):
        score_val = wm.get("similarity_score", 0.0) * 100
        ver_badge = "✅ Verified Text Match" if wm.get("is_verified") else "⚠️ Candidate Page (Unverified Content)"
        ver_color = "#34d399" if wm.get("is_verified") else "#fbbf24"

        with st.expander(
            f"🌐 #{idx} [{wm.get('domain', 'web')}] {wm.get('title', 'Web Result')} — {score_val:.1f}% match ({wm.get('match_type')})",
            expanded=(idx <= 2),
        ):
            wc1, wc2 = st.columns([2, 1])
            with wc1:
                st.markdown(f"**🔗 Source URL:** [{wm.get('url')}]({wm.get('url')})", unsafe_allow_html=True)
                st.markdown(f"**🔎 Query Used:** *\"{wm.get('query_used', '')}\"*")
                if wm.get("snippet"):
                    st.markdown(f"<div style='font-size:0.85rem; color:#cbd5e1; background:#0f172a; padding:8px 12px; border-left:3px solid #6366f1; border-radius:4px; margin:6px 0;'><strong style='color:#f8fafc;'>Search Snippet:</strong> {wm.get('snippet')}</div>", unsafe_allow_html=True)
            with wc2:
                st.markdown(
                    f"""
                    <div style="background:#1e293b; border:1px solid #334155; border-radius:8px; padding:12px;">
                        <div style="font-size:0.78rem; color:#94a3b8;">Verification Status</div>
                        <div style="font-weight:700; color:{ver_color}; font-size:0.9rem; margin-top:2px;">{ver_badge}</div>
                        <div style="font-size:0.75rem; color:#64748b; margin-top:4px;">{wm.get('verification_status', '')}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

st.markdown("<hr style='border:none;border-top:1px solid #334155; margin:24px 0;'>", unsafe_allow_html=True)

# ────────────────────────────────────────────────────────────────────────────
# SECTION 4 — Public PDF Candidates
# ────────────────────────────────────────────────────────────────────────────
render_section_header(
    "4. 📑 Public PDF Candidates",
    "Openly accessible academic and web PDF documents discovered matching query patterns.",
)

if not pdf_candidates:
    st.markdown(
        "<div class='vt-callout'>📑 No matching public PDF documents were discovered for the evaluated queries.</div>",
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        f"<p style='font-size:0.85rem; color:#94a3b8; margin-bottom:12px;'>"
        f"Discovered <strong style='color:#f8fafc;'>{len(pdf_candidates)} public PDF document candidate(s)</strong>. "
        f"<em>Note: A search candidate is not definitive proof of plagiarism.</em>"
        f"</p>",
        unsafe_allow_html=True,
    )
    for idx, pc in enumerate(pdf_candidates, 1):
        score_val = pc.get("similarity_score", 0.0) * 100
        p_badge = "✅ Text Match Verified" if pc.get("is_verified") else "📑 Candidate Document"

        with st.expander(f"📑 #{idx} [{pc.get('domain')}] {pc.get('title')}", expanded=False):
            st.markdown(f"**🔗 PDF Direct Link:** [{pc.get('url')}]({pc.get('url')})")
            st.markdown(f"**Domain:** `{pc.get('domain')}` &nbsp;|&nbsp; **Status:** `{p_badge}` &nbsp;|&nbsp; **Evidence Score:** `{score_val:.1f}%`")
            if pc.get("snippet"):
                st.markdown(f"<div style='font-size:0.85rem; color:#cbd5e1; background:#0f172a; padding:8px 12px; border-left:3px solid #6366f1; border-radius:4px; margin-top:6px;'>{pc.get('snippet')}</div>", unsafe_allow_html=True)
            st.caption(f"Extraction details: {pc.get('verification_status', 'Candidate link')}")

st.markdown("<hr style='border:none;border-top:1px solid #334155; margin:24px 0;'>", unsafe_allow_html=True)

# ────────────────────────────────────────────────────────────────────────────
# SECTION 5 — Matched Passages
# ────────────────────────────────────────────────────────────────────────────
render_section_header(
    "5. 🔍 Matched Passages & Heatmap",
    "Sentence-by-sentence heatmap and side-by-side comparison against source material.",
)

st.markdown(
    """
    <div style="margin-bottom:12px; display:flex; gap:10px; flex-wrap:wrap; font-size:0.82rem; align-items:center;">
        <span style="color:#94a3b8; font-weight:500;">🎨 Colour key:</span>
        <span class="badge-exact">🎯 Exact match</span>
        <span class="badge-paraphrase">🔄 Paraphrase risk</span>
        <span class="badge-high">⚠️ High similarity</span>
        <span class="badge-moderate">📘 Moderate overlap</span>
        <span class="badge-clear">✅ Clear / Independent</span>
    </div>
    """,
    unsafe_allow_html=True,
)

# Heatmap
heatmap_html = (
    "<div style='line-height:2.4; background:#0f172a; padding:18px; border-radius:10px; "
    "border:1px solid #334155; max-height:260px; overflow-y:auto;'>"
)
for s in sentence_matches:
    idx  = s.get("submitted_index", 0)
    cat  = s.get("classification", "Unmatched")
    snippet = s.get("submitted_original", "")

    cfg = {
        "Exact match":        ("#450a0a", "#f87171", "#7f1d1d"),
        "Possible paraphrase":("#2e1065", "#c084fc", "#581c87"),
        "High similarity":    ("#451a03", "#fbbf24", "#78350f"),
        "Moderate similarity":("#172554", "#60a5fa", "#1e40af"),
        "Unmatched":          ("#064e3b", "#34d399", "#065f46"),
    }.get(cat, ("#1e293b", "#94a3b8", "#334155"))

    heatmap_html += (
        f"<span style='background:{cfg[0]}; color:{cfg[1]}; border:1px solid {cfg[2]}; "
        f"padding:4px 9px; margin:2px; border-radius:5px; font-size:0.86rem; display:inline-block;' "
        f"title='Sentence #{idx+1}: {cat}'>#{idx+1} {snippet[:55]}…</span> "
    )
heatmap_html += "</div>"
st.markdown(heatmap_html, unsafe_allow_html=True)

# Sentence inspector
st.markdown("<div style='height:16px;'></div>", unsafe_allow_html=True)
st.markdown("<p style='font-size:0.88rem; color:#94a3b8; margin-bottom:6px;'>🔍 Select a sentence to inspect side-by-side with its matching reference passage:</p>", unsafe_allow_html=True)
sentence_options = [
    f"#{s['submitted_index']+1}  [{s['classification']}]  {s['submitted_original'][:60]}…"
    for s in sentence_matches
]

if sentence_options:
    selected_str = st.selectbox("Sentence inspector", sentence_options, index=0, label_visibility="collapsed")
    selected_idx = int(selected_str.split()[0].replace("#", "")) - 1
    sel_s = sentence_matches[selected_idx]

    ins_c1, ins_c2 = st.columns(2)
    with ins_c1:
        st.markdown(
            f"""
            <div style="background:#1e293b; border:1px solid #334155; border-radius:8px; padding:14px; height:100%;">
                <div style="font-weight:700; color:#f8fafc; font-size:0.88rem; margin-bottom:6px;">
                    📝 Your Sentence #{sel_s['submitted_index']+1}
                </div>
                <div style="font-size:0.92rem; color:#f1f5f9; line-height:1.6;">
                    {sel_s.get('submitted_original', '')}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with ins_c2:
        ref_text = sel_s.get('best_ref_original') or "No matching reference text found."
        st.markdown(
            f"""
            <div style="background:#1e293b; border:1px solid #334155; border-radius:8px; padding:14px; height:100%;">
                <div style="font-weight:700; color:#f8fafc; font-size:0.88rem; margin-bottom:6px;">
                    📚 Matched Source: <em style="color:#38bdf8;">{sel_s.get('best_ref_title', 'None')}</em>
                </div>
                <div style="font-size:0.92rem; color:#cbd5e1; line-height:1.6;">
                    {ref_text}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.markdown("<hr style='border:none;border-top:1px solid #334155; margin:24px 0;'>", unsafe_allow_html=True)

# ────────────────────────────────────────────────────────────────────────────
# SECTION 6 — Citation Review
# ────────────────────────────────────────────────────────────────────────────
render_section_header(
    "6. 📝 Citation Attribution Review",
    "Evaluation of attribution context, nearby in-text citations, and quotation marks.",
)

unattributed = [
    s for s in sentence_matches
    if any(f.get("rule_id") == "RULE-03-UNATTRIBUTED" for f in s.get("flags", []))
]

if unattributed:
    render_callout(
        f"<strong>⚠️ {len(unattributed)} passage(s)</strong> exhibit high similarity without an identified nearby citation pattern. "
        "Review each flagged passage to verify whether an attribution (e.g. <code>(Author, Year)</code> or <code>[1]</code>) is required.",
        kind="warning",
    )
    for u in unattributed:
        lex_pct = u.get("lexical_similarity", 0.0) * 100
        with st.expander(f"⚠️ Sentence #{u['submitted_index']+1} — {lex_pct:.1f}% similarity to '{u.get('best_ref_title', 'Reference')}'"):
            st.markdown(f"**📝 Your Text:** {u.get('submitted_original')}")
            st.markdown(f"**📚 Reference Passage:** *{u.get('best_ref_original')}*")
            st.caption("💡 Advisory: If this idea originated from the reference, add proper scholarly citation.")
else:
    st.markdown(
        "<div class='vt-callout-success'>✓ 📝 No citation omission flags were detected in this analysis.</div>",
        unsafe_allow_html=True,
    )

st.markdown("<hr style='border:none;border-top:1px solid #334155; margin:24px 0;'>", unsafe_allow_html=True)

# ────────────────────────────────────────────────────────────────────────────
# SECTION 7 — Suggested Improvements
# ────────────────────────────────────────────────────────────────────────────
render_section_header(
    "7. 💡 Suggested Improvements",
    "Actionable, ethical writing guidance to strengthen original expression and attribution.",
)

guidance = report.get("review_guidance", {})
recs = guidance.get("recommendations", [])
if not recs:
    recs = [
        "Review flagged passages to decide between direct quotation with citation or original synthesis in your own words.",
        "Ensure all ideas derived from external sources include corresponding bibliographic entries.",
        "Synthesize concepts by comparing multiple viewpoints rather than paraphrasing a single reference linearly.",
    ]

for r in recs:
    st.markdown(f"<div style='margin-bottom:8px; font-size:0.9rem; color:#cbd5e1;'>💡 {r}</div>", unsafe_allow_html=True)

st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
s_col1, s_col2, _ = st.columns([1.8, 1.4, 2])
with s_col1:
    if st.button("✍️  Open Document Review Studio", type="primary", use_container_width=True):
        st.switch_page("pages/5_Review_Assistant.py")
with s_col2:
    if st.button("🔍  Run Another Check", use_container_width=True):
        st.switch_page("pages/1_New_Analysis.py")

st.markdown("<hr style='border:none;border-top:1px solid #334155; margin:24px 0;'>", unsafe_allow_html=True)

# ────────────────────────────────────────────────────────────────────────────
# SECTION 8 — Limitations and Next Steps
# ────────────────────────────────────────────────────────────────────────────
render_section_header(
    "8. ⚠️ Limitations & Next Steps",
    "Scholarly context, system limitations, and report download options.",
)

st.markdown(
    """
    <div style="background:#1e293b; border:1px solid #334155; border-radius:8px; padding:16px 20px; font-size:0.86rem; color:#cbd5e1; line-height:1.6; margin-bottom:20px;">
        <strong style="color:#f8fafc;">⚠️ Important Academic Disclaimers:</strong>
        <ul style="margin-top:6px; margin-bottom:0; padding-left:20px;">
            <li><strong style="color:#f8fafc;">Coverage Bounds:</strong> This system compares against your local Reference Library and authorized public search engine excerpts. It does not possess universal access to paywalled subscription journals, university intranet archives, or private repositories.</li>
            <li><strong style="color:#f8fafc;">Search Snippets vs. Whole Pages:</strong> Search engine snippets are brief excerpts. A snippet match indicates potential similarity, not full-document identity.</li>
            <li><strong style="color:#f8fafc;">Human Evaluation Required:</strong> Standard academic terminology, discipline-specific definitions, and properly cited quotations legitimately produce similarity flags. An algorithmic score is an advisory aid, never an automated determination of plagiarism.</li>
        </ul>
    </div>
    """,
    unsafe_allow_html=True,
)

# Download buttons
st.markdown("<strong style='color:#f8fafc;'>📥 Export Report</strong>", unsafe_allow_html=True)
safe_title = summary.get("submitted_title", "report").replace(" ", "_")[:40]
exp_c1, exp_c2, exp_c3 = st.columns(3)

df = generate_matches_dataframe(report)
with exp_c1:
    csv_data = export_report_csv(df)
    st.download_button(
        "📄  Download CSV",
        data=csv_data,
        file_name=f"veritext_{safe_title}.csv",
        mime="text/csv",
        use_container_width=True,
        help="Download tabular CSV of all sentence comparisons.",
    )

with exp_c2:
    json_data = export_report_json(report)
    st.download_button(
        "📊  Download JSON",
        data=json_data,
        file_name=f"veritext_{safe_title}.json",
        mime="application/json",
        use_container_width=True,
        help="Full machine-readable report with all metrics and metadata.",
    )

with exp_c3:
    html_data = export_report_html(report)
    st.download_button(
        "🌐  Download HTML Report",
        data=html_data,
        file_name=f"veritext_{safe_title}.html",
        mime="text/html",
        use_container_width=True,
        help="Self-contained HTML report with full styling — opens in any browser.",
    )
