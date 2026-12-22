"""Page: My Reports (Analysis History)

Shows saved analysis reports with plain-English summaries.
Supports re-opening reports, deleting records, and privacy settings.
"""

import streamlit as st
import pandas as pd

from plagiarism_engine.ui_common import (
    apply_theme,
    render_brand_header,
    render_callout,
    render_empty_state,
    render_section_header,
    render_sidebar,
)
from plagiarism_engine.database import (
    get_analysis_history,
    get_analysis_by_id,
    delete_analysis_by_id,
    clear_all_history,
    get_setting,
    set_setting,
)

apply_theme()
render_sidebar("history")
render_brand_header(
    page_title="My Reports",
    page_description="View and manage your past similarity checks",
)

# ── Privacy & Data Settings ────────────────────────────────────────────────────
with st.expander("🔒 Data & Privacy Settings", expanded=False):
    st.markdown(
        """
        **How your data is stored:**
        - VeriText AI stores analysis results (metrics and matched passages) in a local SQLite file (`veritext.db`) on this computer.
        - Uploaded files are processed in memory and not saved to disk.
        - No data is transmitted to any external server or cloud service.
        - You can disable report saving or delete all records at any time.
        """
    )
    current_pers = get_setting("history_persistence", "true").lower() == "true"
    new_pers = st.toggle("Save reports automatically after each check", value=current_pers)
    if new_pers != current_pers:
        set_setting("history_persistence", "true" if new_pers else "false")
        st.success(f"Setting updated: reports will {'be saved' if new_pers else 'not be saved'} after each check.")
        st.rerun()

st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

# ── History ────────────────────────────────────────────────────────────────────
history = get_analysis_history(limit=50)

header_c1, header_c2 = st.columns([3, 1])
with header_c1:
    render_section_header(
        f"Saved Reports ({len(history)})",
        "Click 'Open Report' to load a past result into the report viewer.",
    )
with header_c2:
    if history:
        st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)
        if st.button("🗑️  Delete all reports", type="secondary", use_container_width=True):
            st.session_state["confirm_clear_all"] = True

if st.session_state.get("confirm_clear_all", False):
    render_callout(
        "<strong>Delete all reports?</strong> This will permanently remove all saved analysis records. "
        "Your reference library will not be affected.",
        kind="warning",
    )
    ca_c1, ca_c2, _ = st.columns([1, 1, 3])
    with ca_c1:
        if st.button("Yes, delete all", type="primary"):
            clear_all_history()
            st.session_state["confirm_clear_all"] = False
            st.success("All reports deleted.")
            st.rerun()
    with ca_c2:
        if st.button("Cancel"):
            st.session_state["confirm_clear_all"] = False
            st.rerun()

if history:
    for h in history:
        sim_pct = h.get("overall_lexical_similarity", 0.0) * 100

        if sim_pct >= 65:
            sim_label = f"Elevated ({sim_pct:.1f}%)"
            sim_color = "#f87171"
        elif sim_pct >= 35:
            sim_label = f"Moderate ({sim_pct:.1f}%)"
            sim_color = "#fbbf24"
        else:
            sim_label = f"Low ({sim_pct:.1f}%)"
            sim_color = "#34d399"

        with st.expander(
            f"📋  {h['submitted_title']}  ·  🕒 {h['created_at'][:16] if h['created_at'] else '—'}",
            expanded=False,
        ):
            info_c, action_c = st.columns([3, 1])
            with info_c:
                st.markdown(
                    f"""
                    <div style="display:flex; gap:24px; flex-wrap:wrap; font-size:0.88rem; margin-bottom:8px;">
                        <span><strong style="color:#f8fafc;">📊 Similarity</strong><br>
                            <span style="color:{sim_color}; font-weight:700;">{sim_label}</span></span>
                        <span><strong style="color:#f8fafc;">🎯 Exact Matches</strong><br>
                            <span style="color:#cbd5e1;">{h.get('exact_matches_count', 0)} sentences</span></span>
                        <span><strong style="color:#f8fafc;">🔄 Paraphrase Flags</strong><br>
                            <span style="color:#cbd5e1;">{h.get('paraphrase_risk_count', 0)} passages</span></span>
                        <span><strong style="color:#f8fafc;">⚠️ Citation Concerns</strong><br>
                            <span style="color:#cbd5e1;">{h.get('citation_concerns_count', 0)} flagged</span></span>
                        <span><strong style="color:#f8fafc;">📚 References Used</strong><br>
                            <span style="color:#cbd5e1;">{h.get('ref_count', 0)} documents</span></span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            with action_c:
                if st.button("📄  Open Report", key=f"open_hist_{h['id']}", type="primary", use_container_width=True):
                    full_entry = get_analysis_by_id(h["id"])
                    if full_entry and full_entry.get("report_dict"):
                        st.session_state.current_report = full_entry["report_dict"]
                        st.success(f"Loaded: {h['submitted_title']}")
                        st.switch_page("pages/2_Detailed_Report.py")
                    else:
                        st.error("Report data is missing or incomplete.")

                del_key = f"del_hist_{h['id']}"
                if st.button("Delete", key=del_key, use_container_width=True):
                    delete_analysis_by_id(h["id"])
                    st.success("Report deleted.")
                    st.rerun()
else:
    render_empty_state(
        icon="🗂️",
        title="No saved reports yet",
        description=(
            "Completed similarity checks will appear here automatically. "
            "Run your first check to get started."
        ),
    )
    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
    if st.button("🔍  Start a New Check", type="primary"):
        st.switch_page("pages/1_New_Analysis.py")
