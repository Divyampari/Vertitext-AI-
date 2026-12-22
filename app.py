"""VeriText AI — Academic Similarity & Plagiarism Analysis Platform
Homepage / Dashboard
"""

import streamlit as st
import pandas as pd
from datetime import datetime

from plagiarism_engine.ui_common import (
    apply_theme,
    render_brand_header,
    render_callout,
    render_empty_state,
    render_sidebar,
)
from plagiarism_engine.database import (
    get_all_references,
    get_analysis_history,
    get_setting,
    init_db,
)
from plagiarism_engine.semantic_analysis import is_semantic_available

# ── Page Config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="VeriText AI — Academic Similarity Analyzer",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()
init_db()

# ── Single Shared Sidebar Navigation ──────────────────────────────────────────
render_sidebar("home")

# ── Real Data ──────────────────────────────────────────────────────────────────
references = get_all_references()
history    = get_analysis_history(limit=100)

total_refs     = len(references)
total_analyses = len(history)
recent_history = history[:5]

total_exact_matches    = sum(h.get("exact_matches_count", 0)    for h in history)
total_citation_concerns= sum(h.get("citation_concerns_count", 0) for h in history)

avg_sim = (
    sum(h.get("overall_lexical_similarity", 0.0) for h in history) / total_analyses
    if total_analyses > 0 else 0.0
)

# ── Hero Section ───────────────────────────────────────────────────────────────
st.markdown(
    """
    <div class="vt-hero">
        <div class="vt-hero-title">Check Your Writing. Find Similar Sources. Improve with Confidence.</div>
        <div class="vt-hero-desc">
            Compare your document with available reference materials and publicly searchable web sources,
            review matching passages, check potential citation issues, and improve your writing.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── CTA buttons under hero ─────────────────────────────────────────────────────
hero_c1, hero_c2, hero_c3 = st.columns([1.8, 1.4, 3])
with hero_c1:
    if st.button("🔍  Start a Similarity Check", type="primary", use_container_width=True):
        st.switch_page("pages/1_New_Analysis.py")
with hero_c2:
    if st.button("ℹ️  How It Works", use_container_width=True):
        st.switch_page("pages/6_About.py")

st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

# ── 3-step guide ──────────────────────────────────────────────────────────────
step_c1, step_c2, step_c3 = st.columns(3)
steps = [
    ("Step 1", "Upload or Paste",
     "Upload a document (PDF, DOCX, TXT) or paste your draft directly. Give it a title to save it in your history."),
    ("Step 2", "Review Matching Sources",
     "Compare against your reference library and public web sources. Review matched passages and citation concerns."),
    ("Step 3", "Review & Edit in Studio",
     "Use the Document Review Studio to inspect mistakes, edit directly in your browser, and download corrected drafts."),
]
for col, (num, title, desc) in zip([step_c1, step_c2, step_c3], steps):
    with col:
        st.markdown(
            f"""
            <div class="vt-step-card">
                <div class="vt-step-number">{num}</div>
                <div class="vt-step-title">{title}</div>
                <div class="vt-step-desc">{desc}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

# ── Comparison Sources Explanation ────────────────────────────────────────────
st.markdown(
    """
    <div style="background:#1e293b; border:1px solid #334155; border-radius:10px; padding:18px 22px; margin-top:16px;">
        <div style="font-weight:700; color:#f8fafc; font-size:1rem; margin-bottom:8px;">
            📚 Available Comparison Sources
        </div>
        <div style="font-size:0.88rem; color:#cbd5e1; line-height:1.65;">
            <strong>🏠 Local Reference Library:</strong> Documents stored in your library (textbooks, peer papers, course readings) analyzed 100% locally on your machine.<br>
            <strong>🌐 Public Web &amp; PDF Search:</strong> Optional online query against publicly indexed web content and open PDFs using the configured search provider.
            <div style="margin-top:6px; font-size:0.8rem; color:#94a3b8;">
                <em>🛡️ Note: VeriText AI searches indexed reference material and does not claim universal access to paywalled subscription journals or private databases.</em>
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown("<hr class='vt-divider'>", unsafe_allow_html=True)

# ── Summary Metrics ────────────────────────────────────────────────────────────
st.markdown("<h3 style='color:#f8fafc; margin-bottom:16px;'>📊 Your Activity at a Glance</h3>", unsafe_allow_html=True)

m1, m2, m3, m4 = st.columns(4)

with m1:
    st.markdown(
        f"""
        <div class="vt-metric-card">
            <div class="vt-metric-label">📄 Documents Checked</div>
            <div class="vt-metric-value" style="color:#818cf8;">{total_analyses}</div>
            <div class="vt-metric-desc">Similarity analyses completed</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with m2:
    st.markdown(
        f"""
        <div class="vt-metric-card">
            <div class="vt-metric-label">📚 Reference Library</div>
            <div class="vt-metric-value" style="color:#34d399;">{total_refs}</div>
            <div class="vt-metric-desc">Active comparison documents</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with m3:
    sim_display = f"{avg_sim*100:.1f}%" if total_analyses > 0 else "—"
    st.markdown(
        f"""
        <div class="vt-metric-card">
            <div class="vt-metric-label">📈 Average Similarity</div>
            <div class="vt-metric-value" style="color:#fbbf24;">{sim_display}</div>
            <div class="vt-metric-desc">Across all historical checks</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with m4:
    st.markdown(
        f"""
        <div class="vt-metric-card">
            <div class="vt-metric-label">⚠️ Citation Concerns</div>
            <div class="vt-metric-value" style="color:#f87171;">{total_citation_concerns}</div>
            <div class="vt-metric-desc">Flagged for attribution review</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("<div style='height:20px;'></div>", unsafe_allow_html=True)

# ── Recent Checks & Feature Shortcuts ─────────────────────────────────────────
left_col, right_col = st.columns([2, 1])

with left_col:
    st.markdown("<h3 style='color:#f8fafc; margin-bottom:12px;'>🕒 Recent Checks</h3>", unsafe_allow_html=True)

    if recent_history:
        rows = []
        for h in recent_history:
            sim_val = h.get("overall_lexical_similarity", 0.0) * 100
            # Plain-language similarity label
            if sim_val >= 65:
                sim_label = f"🔴 High ({sim_val:.1f}%)"
            elif sim_val >= 35:
                sim_label = f"🟠 Moderate ({sim_val:.1f}%)"
            else:
                sim_label = f"🟢 Low ({sim_val:.1f}%)"

            rows.append({
                "📄 Title": h["submitted_title"],
                "📅 Date": h["created_at"][:16] if h["created_at"] else "—",
                "📊 Similarity": sim_label,
                "🎯 Exact Matches": h.get("exact_matches_count", 0),
                "⚠️ Citation Flags": h.get("citation_concerns_count", 0),
            })

        st.dataframe(
            pd.DataFrame(rows),
            use_container_width=True,
            hide_index=True,
        )
        if st.button("🗂️  View All Reports →", use_container_width=False):
            st.switch_page("pages/4_Analysis_History.py")
    else:
        render_empty_state(
            icon="🔍",
            title="No checks yet",
            description="Run your first similarity check and your results will appear here.",
        )
        st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
        if st.button("🔍  Start Your First Check", type="primary"):
            st.switch_page("pages/1_New_Analysis.py")

with right_col:
    st.markdown("<h3 style='color:#f8fafc; margin-bottom:12px;'>⚡ Quick Access</h3>", unsafe_allow_html=True)

    shortcuts = [
        ("🔍", "New Similarity Check", "Compare text or files against your library.", "pages/1_New_Analysis.py"),
        ("📚", "Reference Library", "Upload and manage course or peer documents.", "pages/3_Reference_Library.py"),
        ("✍️", "Document Review Studio", "Inspect mistakes, edit in-browser, and download corrected documents.", "pages/5_Review_Assistant.py"),
    ]
    for icon, title, desc, page in shortcuts:
        st.markdown(
            f"""
            <div class="vt-action-card" style="margin-bottom:12px;">
                <span style="font-size:1.6rem; display:block; margin-bottom:6px;">{icon}</span>
                <div class="vt-action-card-title">{title}</div>
                <div class="vt-action-card-body">{desc}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.markdown("<hr class='vt-divider'>", unsafe_allow_html=True)

# ── Technical Details (Collapsed) ─────────────────────────────────────────────
with st.expander("⚙️ System & Engine Information", expanded=False):
    sem_avail, sem_msg = is_semantic_available()

    tcol1, tcol2 = st.columns(2)
    with tcol1:
        st.markdown(
            f"""
            <div style="background:#1e293b; border:1px solid #334155; border-radius:10px; padding:18px;">
                <div style="font-size:0.9rem; font-weight:700; color:#f8fafc; margin-bottom:12px;">🛠️ Engine Component Status</div>
                <div class="vt-engine-item">
                    <span class="vt-engine-label">🔍 Lexical Overlap (TF-IDF + N-Grams)</span>
                    <span class="vt-engine-value-ok">✅ Active</span>
                </div>
                <div class="vt-engine-item">
                    <span class="vt-engine-label">🧠 Semantic Neural Matching (MiniLM)</span>
                    <span class="{'vt-engine-value-ok' if sem_avail else 'vt-engine-value-warn'}">{'✅ Active' if sem_avail else '⚠️ Text-only fallback'}</span>
                </div>
                <div class="vt-engine-item">
                    <span class="vt-engine-label">📝 Citation Context Detection</span>
                    <span class="vt-engine-value-ok">✅ Active</span>
                </div>
                <div class="vt-engine-item">
                    <span class="vt-engine-label">⚖️ Rule-Based Academic Reasoning</span>
                    <span class="vt-engine-value-ok">✅ Active</span>
                </div>
                <div class="vt-engine-item">
                    <span class="vt-engine-label">🔒 Local Execution &amp; Storage</span>
                    <span class="vt-engine-value-info">🛡️ SQLite (veritext.db)</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with tcol2:
        render_callout(
            "<strong>About similarity scores:</strong> Scores show how closely your text matches "
            "the documents in your reference library. A high score is not proof of plagiarism — "
            "common academic phrases, direct quotations with proper attribution, and shared technical "
            "terminology will also register as similar text. Always review flagged passages in context.",
            kind="info",
        )
        if not sem_avail:
            render_callout(
                f"<strong>Semantic matching unavailable:</strong> {sem_msg} "
                "The application will use text-based similarity only, which may miss paraphrased passages.",
                kind="warning",
            )
