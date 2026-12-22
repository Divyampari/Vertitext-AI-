"""Shared UI components, theme styling, and state management for VeriText AI."""

import streamlit as st
from plagiarism_engine.database import init_db

THEME_CSS = """
<style>
    /* Google Fonts — Inter & JetBrains Mono */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    }

    /* ─── High-Contrast Dark Mode Palette ─── */
    :root {
        --vt-bg:            #0b1120;
        --vt-surface:       #1e293b;
        --vt-surface-elev:  #283548;
        --vt-border:        #334155;
        --vt-border-subtle: #1e293b;
        --vt-text-primary:  #f8fafc;
        --vt-text-secondary:#cbd5e1;
        --vt-text-muted:    #94a3b8;
        --vt-accent:        #818cf8;
        --vt-accent-light:  #a5b4fc;
        --vt-accent-pale:   rgba(99, 102, 241, 0.16);
        --vt-accent-border: #6366f1;
        --vt-danger:        #f87171;
        --vt-danger-pale:   rgba(239, 68, 68, 0.18);
        --vt-danger-border: #ef4444;
        --vt-warning:       #fbbf24;
        --vt-warning-pale:  rgba(245, 158, 11, 0.18);
        --vt-warning-border:#f59e0b;
        --vt-success:       #34d399;
        --vt-success-pale:  rgba(16, 185, 129, 0.18);
        --vt-success-border:#10b981;
        --vt-violet:        #c084fc;
        --vt-violet-pale:   rgba(168, 85, 247, 0.18);
        --vt-violet-border: #a855f7;
        --vt-shadow-sm:  0 1px 3px rgba(0,0,0,0.4), 0 1px 2px rgba(0,0,0,0.3);
        --vt-shadow-md:  0 4px 14px rgba(0,0,0,0.5), 0 2px 6px rgba(0,0,0,0.35);
        --vt-radius:     10px;
        --vt-radius-sm:  6px;
        --vt-radius-lg:  14px;
    }

    /* ─── App Background ─── */
    .stApp {
        background-color: var(--vt-bg) !important;
        color: var(--vt-text-primary) !important;
    }

    /* ─── Dark Mode Sidebar ─── */
    section[data-testid="stSidebar"] {
        background-color: #0f172a !important;
        border-right: 1px solid var(--vt-border) !important;
        box-shadow: 2px 0 12px rgba(0,0,0,0.4) !important;
    }
    section[data-testid="stSidebar"] * {
        color: var(--vt-text-primary) !important;
    }
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] label {
        color: var(--vt-text-secondary) !important;
    }
    section[data-testid="stSidebar"] a {
        color: var(--vt-text-secondary) !important;
        border-radius: var(--vt-radius-sm);
        transition: all 0.15s ease;
    }
    section[data-testid="stSidebar"] a:hover {
        background: var(--vt-accent-pale) !important;
        color: var(--vt-accent-light) !important;
    }

    /* ─── Headings & Body Text (High Contrast) ─── */
    h1, h2, h3, h4, h5, h6 {
        color: var(--vt-text-primary) !important;
        font-weight: 700 !important;
    }
    p, li, label, div {
        color: var(--vt-text-secondary);
    }
    strong, b {
        color: var(--vt-text-primary) !important;
    }

    /* ─── Main Container Padding ─── */
    .block-container {
        padding-top: 1.5rem !important;
        padding-bottom: 2.5rem !important;
    }

    /* ─── Brand Header (Dark Gradient) ─── */
    .vt-brand-box {
        background: linear-gradient(135deg, #312e81 0%, #1e1b4b 60%, #4338ca 100%);
        border: 1px solid #4338ca;
        border-radius: var(--vt-radius-lg);
        padding: 22px 28px;
        margin-bottom: 24px;
        box-shadow: var(--vt-shadow-md);
    }
    .vt-title {
        font-size: 1.75rem;
        font-weight: 800;
        color: #ffffff !important;
        margin: 0;
        letter-spacing: -0.02em;
        line-height: 1.2;
    }
    .vt-subtitle {
        color: #e0e7ff !important;
        font-size: 0.92rem;
        margin-top: 5px;
        margin-bottom: 0;
        font-weight: 400;
    }
    .vt-badge {
        background: rgba(255,255,255,0.15);
        color: #ffffff !important;
        border: 1px solid rgba(255,255,255,0.3);
        padding: 5px 14px;
        border-radius: 20px;
        font-size: 0.78rem;
        font-weight: 600;
    }

    /* ─── Metric Cards (High Contrast Dark) ─── */
    .vt-metric-card {
        background: var(--vt-surface);
        border: 1px solid var(--vt-border);
        border-radius: var(--vt-radius);
        padding: 18px;
        text-align: center;
        box-shadow: var(--vt-shadow-sm);
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    .vt-metric-card:hover {
        border-color: var(--vt-accent);
        transform: translateY(-2px);
    }
    .vt-metric-value {
        font-size: 2.1rem;
        font-weight: 800;
        line-height: 1.15;
        margin: 8px 0 4px;
    }
    .vt-metric-label {
        font-size: 0.8rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: var(--vt-text-muted);
        font-weight: 600;
    }
    .vt-metric-desc {
        font-size: 0.76rem;
        color: var(--vt-text-secondary);
        margin-top: 3px;
    }

    /* ─── Step Cards (Hero) ─── */
    .vt-hero {
        background: linear-gradient(135deg, #1e1b4b 0%, #312e81 50%, #4338ca 100%);
        border: 1px solid #4f46e5;
        border-radius: var(--vt-radius-lg);
        padding: 44px 36px;
        margin-bottom: 28px;
        text-align: center;
        box-shadow: var(--vt-shadow-md);
    }
    .vt-hero-title {
        font-size: 2.2rem;
        font-weight: 800;
        color: #ffffff !important;
        line-height: 1.25;
        margin-bottom: 12px;
        letter-spacing: -0.02em;
    }
    .vt-hero-desc {
        font-size: 1.05rem;
        color: #e2e8f0 !important;
        max-width: 650px;
        margin: 0 auto 24px;
        line-height: 1.6;
    }
    .vt-step-card {
        background: rgba(15, 23, 42, 0.65);
        border: 1px solid rgba(148, 163, 184, 0.25);
        border-radius: var(--vt-radius);
        padding: 20px;
        text-align: left;
        backdrop-filter: blur(6px);
    }
    .vt-step-number {
        font-size: 0.74rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: #a5b4fc !important;
        margin-bottom: 4px;
    }
    .vt-step-title {
        font-size: 1.02rem;
        font-weight: 700;
        color: #ffffff !important;
        margin-bottom: 5px;
    }
    .vt-step-desc {
        font-size: 0.86rem;
        color: #cbd5e1 !important;
        line-height: 1.5;
    }

    /* ─── Dark Mode Callouts ─── */
    .vt-callout {
        background: rgba(99, 102, 241, 0.14);
        border-left: 4px solid #818cf8;
        border-radius: 0 var(--vt-radius-sm) var(--vt-radius-sm) 0;
        padding: 14px 18px;
        margin: 14px 0;
        font-size: 0.88rem;
        color: #e2e8f0 !important;
    }
    .vt-callout strong { color: #a5b4fc !important; }

    .vt-callout-warning {
        background: rgba(245, 158, 11, 0.14);
        border-left: 4px solid #fbbf24;
        border-radius: 0 var(--vt-radius-sm) var(--vt-radius-sm) 0;
        padding: 14px 18px;
        margin: 14px 0;
        font-size: 0.88rem;
        color: #fef3c7 !important;
    }
    .vt-callout-warning strong { color: #fde68a !important; }

    .vt-callout-success {
        background: rgba(16, 185, 129, 0.14);
        border-left: 4px solid #34d399;
        border-radius: 0 var(--vt-radius-sm) var(--vt-radius-sm) 0;
        padding: 14px 18px;
        margin: 14px 0;
        font-size: 0.88rem;
        color: #d1fae5 !important;
    }
    .vt-callout-success strong { color: #6ee7b7 !important; }

    /* ─── Badges (Glow in Dark Mode) ─── */
    .badge-exact {
        background: rgba(239, 68, 68, 0.22);
        color: #fca5a5 !important;
        border: 1px solid #ef4444;
        padding: 3px 10px;
        border-radius: 20px;
        font-size: 0.78rem;
        font-weight: 600;
    }
    .badge-paraphrase {
        background: rgba(168, 85, 247, 0.22);
        color: #d8b4fe !important;
        border: 1px solid #a855f7;
        padding: 3px 10px;
        border-radius: 20px;
        font-size: 0.78rem;
        font-weight: 600;
    }
    .badge-high {
        background: rgba(245, 158, 11, 0.22);
        color: #fde68a !important;
        border: 1px solid #f59e0b;
        padding: 3px 10px;
        border-radius: 20px;
        font-size: 0.78rem;
        font-weight: 600;
    }
    .badge-moderate {
        background: rgba(59, 130, 246, 0.22);
        color: #93c5fd !important;
        border: 1px solid #3b82f6;
        padding: 3px 10px;
        border-radius: 20px;
        font-size: 0.78rem;
        font-weight: 600;
    }
    .badge-clear {
        background: rgba(16, 185, 129, 0.22);
        color: #6ee7b7 !important;
        border: 1px solid #10b981;
        padding: 3px 10px;
        border-radius: 20px;
        font-size: 0.78rem;
        font-weight: 600;
    }

    /* ─── Heatmap Pills ─── */
    .heatmap-pill {
        display: inline-block;
        padding: 5px 10px;
        margin: 3px 2px;
        border-radius: var(--vt-radius-sm);
        font-size: 0.86rem;
        line-height: 1.4;
        border: 1px solid transparent;
    }

    /* ─── Dividers & Section Titles ─── */
    .vt-divider {
        border: none;
        border-top: 1px solid var(--vt-border);
        margin: 24px 0;
    }
    .vt-section-title {
        font-size: 1.15rem;
        font-weight: 700;
        color: var(--vt-text-primary) !important;
        margin-bottom: 4px;
    }
    .vt-section-desc {
        font-size: 0.88rem;
        color: var(--vt-text-muted) !important;
        margin-bottom: 16px;
    }

    /* ─── Status Banners ─── */
    .vt-status-banner {
        border-radius: var(--vt-radius);
        padding: 20px 24px;
        margin-bottom: 24px;
        border: 1px solid;
    }
    .vt-status-red   { background: rgba(239, 68, 68, 0.15); border-color: #ef4444; }
    .vt-status-amber { background: rgba(245, 158, 11, 0.15); border-color: #f59e0b; }
    .vt-status-green { background: rgba(16, 185, 129, 0.15); border-color: #10b981; }

    /* ─── Action Cards ─── */
    .vt-action-card {
        background: var(--vt-surface);
        border: 1px solid var(--vt-border);
        border-radius: var(--vt-radius);
        padding: 18px 20px;
        margin-bottom: 14px;
        box-shadow: var(--vt-shadow-sm);
    }
    .vt-action-card-title {
        font-size: 1rem;
        font-weight: 600;
        color: var(--vt-text-primary) !important;
        margin-bottom: 6px;
    }
    .vt-action-card-body {
        font-size: 0.88rem;
        color: var(--vt-text-secondary) !important;
        line-height: 1.6;
    }
    .vt-action-card-meta {
        font-size: 0.8rem;
        color: var(--vt-accent-light);
        margin-top: 8px;
    }

    /* ─── Passage Boxes ─── */
    .vt-passage-box {
        background: #1e293b;
        border: 1px solid var(--vt-border);
        border-radius: var(--vt-radius-sm);
        padding: 14px 16px;
        font-size: 0.92rem;
        color: #f8fafc !important;
        line-height: 1.65;
    }
    .vt-passage-box-match {
        background: rgba(239, 68, 68, 0.15);
        border: 1px solid #ef4444;
        border-radius: var(--vt-radius-sm);
        padding: 14px 16px;
        font-size: 0.92rem;
        color: #fecaca !important;
        line-height: 1.65;
    }
    .vt-passage-box-ref {
        background: rgba(16, 185, 129, 0.15);
        border: 1px solid #10b981;
        border-radius: var(--vt-radius-sm);
        padding: 14px 16px;
        font-size: 0.92rem;
        color: #a7f3d0 !important;
        line-height: 1.65;
    }

    /* ─── Empty State ─── */
    .vt-empty-state {
        background: var(--vt-surface);
        border: 2px dashed var(--vt-border);
        border-radius: var(--vt-radius-lg);
        padding: 40px 30px;
        text-align: center;
    }
    .vt-empty-state-icon { font-size: 2.4rem; margin-bottom: 12px; display: block; }
    .vt-empty-state-title {
        font-size: 1.1rem;
        font-weight: 700;
        color: var(--vt-text-primary) !important;
        margin-bottom: 6px;
    }
    .vt-empty-state-desc {
        font-size: 0.9rem;
        color: var(--vt-text-muted) !important;
        line-height: 1.5;
    }

    /* ─── Form Inputs in Dark Mode ─── */
    .stTextInput input, .stTextArea textarea {
        background-color: #1e293b !important;
        color: #f8fafc !important;
        border: 1px solid var(--vt-border) !important;
        border-radius: var(--vt-radius-sm) !important;
    }
    .stTextInput input:focus, .stTextArea textarea:focus {
        border-color: var(--vt-accent) !important;
        box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.25) !important;
    }
    .stSelectbox [data-baseweb="select"] {
        background-color: #1e293b !important;
        border: 1px solid var(--vt-border) !important;
        color: #f8fafc !important;
    }
    .stSelectbox [data-baseweb="select"] * {
        color: #f8fafc !important;
    }
    .stExpander {
        border: 1px solid var(--vt-border) !important;
        border-radius: var(--vt-radius) !important;
        background: var(--vt-surface) !important;
    }
    .stExpander summary {
        color: var(--vt-text-primary) !important;
    }

    /* ─── Streamlit Buttons ─── */
    .stButton > button {
        border-radius: var(--vt-radius-sm) !important;
        font-weight: 600 !important;
        font-size: 0.9rem !important;
        transition: all 0.15s ease !important;
        background: #1e293b !important;
        color: #f8fafc !important;
        border: 1px solid var(--vt-border) !important;
    }
    .stButton > button:hover {
        background: #334155 !important;
        border-color: #64748b !important;
        color: #ffffff !important;
    }
    .stButton > button[kind="primary"] {
        background: #4f46e5 !important;
        border-color: #6366f1 !important;
        color: #ffffff !important;
    }
    .stButton > button[kind="primary"]:hover {
        background: #4338ca !important;
        border-color: #4f46e5 !important;
        box-shadow: 0 4px 14px rgba(99, 102, 241, 0.45) !important;
    }
    .stTabs [data-baseweb="tab-list"] {
        background: #0f172a !important;
        border: 1px solid var(--vt-border) !important;
        border-radius: var(--vt-radius-sm) !important;
        padding: 4px !important;
    }
    .stTabs [data-baseweb="tab"] {
        color: var(--vt-text-secondary) !important;
        border-radius: 4px !important;
    }
    .stTabs [aria-selected="true"] {
        background: var(--vt-surface) !important;
        color: var(--vt-accent-light) !important;
        font-weight: 600 !important;
    }

    /* ─── Document Review Studio Styles ─── */
    .vt-studio-legend {
        display: flex;
        flex-wrap: wrap;
        gap: 12px;
        background: #1e293b;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 12px 16px;
        margin-bottom: 16px;
        align-items: center;
    }
    .vt-legend-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        font-size: 0.8rem;
        font-weight: 600;
        padding: 4px 10px;
        border-radius: 4px;
    }
    .vt-issue-card {
        background: #1e293b;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 14px 16px;
        margin-bottom: 12px;
        transition: border-color 0.2s ease;
    }
    .vt-issue-card:hover {
        border-color: #64748b;
    }
    .vt-diff-container {
        background: #0f172a;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 14px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.86rem;
        max-height: 480px;
        overflow-y: auto;
    }
</style>
"""


def apply_theme():
    """Apply styling and ensure DB initialization in Streamlit session."""
    st.markdown(THEME_CSS, unsafe_allow_html=True)
    if "db_initialized" not in st.session_state:
        init_db()
        st.session_state.db_initialized = True
    if "current_report" not in st.session_state:
        st.session_state.current_report = None
    if "selected_sentence_index" not in st.session_state:
        st.session_state.selected_sentence_index = 0
    if "sentence_resolutions" not in st.session_state:
        st.session_state.sentence_resolutions = {}


def render_brand_header(page_title: str, page_description: str):
    """Render consistent header banner across pages."""
    apply_theme()
    st.markdown(
        f"""
        <div class="vt-brand-box">
            <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:16px;">
                <div>
                    <h1 class="vt-title">VeriText AI</h1>
                    <p class="vt-subtitle">{page_title} &nbsp;·&nbsp; {page_description}</p>
                </div>
                <div style="padding-top:2px;">
                    <span class="vt-badge">v1.0 · Local AI</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


def render_metric_card(label: str, value, color: str = "var(--vt-accent)", description: str = ""):
    """Render a single metric card."""
    desc_html = f'<div class="vt-metric-desc">{description}</div>' if description else ""
    return f"""
    <div class="vt-metric-card">
        <div class="vt-metric-label">{label}</div>
        <div class="vt-metric-value" style="color:{color};">{value}</div>
        {desc_html}
    </div>
    """


def render_section_header(title: str, description: str = ""):
    """Render a clean section title with optional description."""
    desc_html = f'<p class="vt-section-desc">{description}</p>' if description else ""
    st.markdown(
        f'<h3 class="vt-section-title">{title}</h3>{desc_html}',
        unsafe_allow_html=True
    )


def render_callout(text: str, kind: str = "info"):
    """Render a left-bordered callout box (info, warning, success)."""
    cls = {
        "info": "vt-callout",
        "warning": "vt-callout-warning",
        "success": "vt-callout-success",
    }.get(kind, "vt-callout")
    st.markdown(f'<div class="{cls}">{text}</div>', unsafe_allow_html=True)


def render_empty_state(icon: str, title: str, description: str):
    """Render an empty-state placeholder."""
    st.markdown(
        f"""
        <div class="vt-empty-state">
            <span class="vt-empty-state-icon">{icon}</span>
            <div class="vt-empty-state-title">{title}</div>
            <div class="vt-empty-state-desc">{description}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


# CSS injected once to hide the native Streamlit multipage nav header/list
# This works together with showSidebarNavigation=false in .streamlit/config.toml
_HIDE_NATIVE_NAV_CSS = """
<style>
    /* Hide Streamlit's auto-generated multipage navigation list and its header */
    [data-testid="stSidebarNavItems"],
    [data-testid="stSidebarNav"],
    [data-testid="collapsedControl"],
    section[data-testid="stSidebar"] > div:first-child > div:first-child > div:nth-child(1) > div > ul {
        display: none !important;
    }
    /* Remove the extra top padding Streamlit adds above the nav */
    section[data-testid="stSidebar"] > div:first-child {
        padding-top: 0 !important;
    }
    /* Sidebar inner scroll area padding */
    section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
        padding-top: 1rem !important;
        padding-bottom: 1.5rem !important;
    }
</style>
"""


def render_sidebar(active_page: str = ""):
    """Render the single, shared VeriText AI sidebar navigation.

    Call this once per page BEFORE any main-content rendering.
    Pass the active page path so it can be highlighted.

    Args:
        active_page: one of 'home', 'analysis', 'report', 'library',
                     'history', 'assistant', 'about'.
    """
    # Belt-and-suspenders: inject CSS to hide native nav in case config.toml
    # is not yet picked up (e.g. first load or cached session).
    st.markdown(_HIDE_NATIVE_NAV_CSS, unsafe_allow_html=True)

    with st.sidebar:
        # ── Brand ──────────────────────────────────────────────────────────
        st.markdown(
            """
            <div style="padding:16px 8px 12px; border-bottom:1px solid #334155; margin-bottom:12px;">
                <div style="font-size:1.2rem; font-weight:800; color:#818cf8; letter-spacing:-0.01em;">
                    🛡️ VeriText AI
                </div>
                <div style="font-size:0.76rem; color:#94a3b8; margin-top:2px; font-weight:500;">
                    ⚡ Academic Similarity &amp; Originality
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # ── Navigation links ────────────────────────────────────────────────
        st.page_link("app.py",                      label="🏠  Home")
        st.page_link("pages/1_New_Analysis.py",     label="🔍  New Similarity Check")
        st.page_link("pages/2_Detailed_Report.py",  label="📊  Detailed Report")
        st.page_link("pages/3_Reference_Library.py",label="📚  Reference Library")
        st.page_link("pages/4_Analysis_History.py", label="🗂️  My Reports")
        st.page_link("pages/5_Review_Assistant.py", label="✍️  Document Review Studio")
        st.page_link("pages/6_About.py",            label="ℹ️  How It Works")

        # ── Privacy note ────────────────────────────────────────────────────
        st.markdown("<div style='height:16px;'></div>", unsafe_allow_html=True)
        st.markdown(
            """
            <div style="background:rgba(99, 102, 241, 0.15); border-left:3px solid #818cf8;
                        border-radius:0 6px 6px 0; padding:12px 14px;
                        font-size:0.8rem; color:#e0e7ff; line-height:1.55;">
                <strong>🔒 Privacy First:</strong> Your documents are processed locally on your system.
                Web checks send only short, distinctive excerpts to the search provider.
            </div>
            """,
            unsafe_allow_html=True,
        )
