"""VeriText AI — Interactive Document Review Studio & Originality Workspace

Guided multi-category document review, mistake detection, interactive editing,
color-coded highlighting, diff comparison, and multi-format downloading.

Tabs:
1. 📝 Document Review Studio (Upload/paste, two-panel inspection, direct editing, accept/reject suggestions, TXT/DOCX/PDF download)
2. 🛠️ Interactive Originality Studio (Passage-by-passage evidence, guided explanations, instant recheck — fully bug-fixed)
3. 📋 Prioritized Action Items & Sources
4. ✅ Passage Resolution Tracker & Export
"""

import re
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
from plagiarism_engine.file_extraction import extract_document
from plagiarism_engine.document_review import (
    analyze_document_issues,
    generate_highlighted_document_html,
    apply_issue_correction,
    compute_document_diff,
    export_document_as_txt,
    export_document_as_docx,
    export_document_as_pdf,
    CATEGORY_COLORS,
)
from plagiarism_engine.citation_analysis import perform_citation_and_reference_review

apply_theme()
render_sidebar("assistant")
render_brand_header(
    page_title="Document Review Studio & Assistant",
    page_description="Inspect document mistakes, edit directly in-browser, review citations, and download corrected files",
)

# ── Session State Initialization ──────────────────────────────────────────────
report = st.session_state.get("current_report")

if "original_document_text" not in st.session_state:
    st.session_state.original_document_text = ""
if "edited_document_text" not in st.session_state:
    st.session_state.edited_document_text = ""
if "document_title" not in st.session_state:
    st.session_state.document_title = "Reviewed Document"
if "document_issues" not in st.session_state:
    st.session_state.document_issues = []
if "accepted_issue_ids" not in st.session_state:
    st.session_state.accepted_issue_ids = set()
if "rejected_issue_ids" not in st.session_state:
    st.session_state.rejected_issue_ids = set()
if "edit_mode_active" not in st.session_state:
    st.session_state.edit_mode_active = False
if "show_diff_preview" not in st.session_state:
    st.session_state.show_diff_preview = False
if "revisions" not in st.session_state:
    st.session_state.revisions = {}
if "sentence_resolutions" not in st.session_state:
    st.session_state.sentence_resolutions = {}

# If report is loaded and original document text is empty, initialize from report
if report and not st.session_state.original_document_text:
    submitted_text = report.get("submitted_text", "")
    if not submitted_text:
        # Reconstruct from sentence matches if submitted_text not explicitly saved
        submitted_text = " ".join(s.get("submitted_original", "") for s in report.get("sentence_matches", []))
    if submitted_text:
        st.session_state.original_document_text = submitted_text
        st.session_state.edited_document_text = submitted_text
        st.session_state.document_title = report.get("summary", {}).get("submitted_title", "My Document")

# ── Main Tabs ──────────────────────────────────────────────────────────────────
tab_studio, tab_orig_studio, tab_guidance, tab_tracker = st.tabs([
    "📝  Document Review Studio",
    "🛠️  Originality Studio",
    "📋  Action Items & Sources",
    "✅  Resolution Tracker",
])

# ─────────────────────────────────────────────────────────────────────────────
# TAB 1 — DOCUMENT REVIEW STUDIO (Main Feature)
# ─────────────────────────────────────────────────────────────────────────────
with tab_studio:
    render_section_header(
        "📝 Interactive Document Review & Editing Studio",
        "Inspect extracted text, review 8 categories of detected issues, edit directly, and download corrected versions.",
    )

    # Document Input Section
    with st.expander("📥 Document Input & Source (Upload or Change Document)", expanded=(not bool(st.session_state.original_document_text))):
        st.markdown("<p style='font-size:0.88rem; color:#cbd5e1;'>Provide a document to inspect and edit. Supported formats: <strong>TXT, PDF, DOCX</strong>, or directly pasted text. Original files are never modified.</p>", unsafe_allow_html=True)
        in_c1, in_c2 = st.columns([1, 1], gap="medium")
        
        with in_c1:
            input_method = st.radio("Choose input method:", ["📤 Upload Document (PDF, DOCX, TXT)", "✍️ Directly Paste Text"], horizontal=True)
            doc_title_input = st.text_input("Document Name / Title:", value=st.session_state.document_title)

        with in_c2:
            new_text_loaded = ""
            if input_method == "📤 Upload Document (PDF, DOCX, TXT)":
                uploaded_file = st.file_uploader(
                    "Choose file:",
                    type=["txt", "pdf", "docx"],
                    help="Upload a PDF, Microsoft Word (.docx), or plain text (.txt) file up to 20MB."
                )
                if uploaded_file is not None:
                    # Validate file size
                    file_bytes = uploaded_file.getvalue()
                    if len(file_bytes) == 0:
                        st.error("Uploaded file is empty (0 bytes).")
                    elif len(file_bytes) > 20 * 1024 * 1024:
                        st.error("File exceeds maximum allowable size (20 MB).")
                    else:
                        ext_res = extract_document(file_bytes, uploaded_file.name)
                        if ext_res["success"]:
                            new_text_loaded = ext_res["text"]
                            st.success(f"✓ Extracted {len(new_text_loaded.split()):,} words from '{uploaded_file.name}'")
                        else:
                            st.error(f"Extraction error: {ext_res.get('error', 'Unknown extraction failure')}")
                            if ext_res.get("is_scanned"):
                                st.warning("Scanned document detected: This PDF contains non-searchable image scans. OCR is required.")
            else:
                pasted = st.text_area("Paste document text here:", height=180, placeholder="Paste your essay, thesis draft, or research paper...")
                if pasted.strip():
                    new_text_loaded = pasted.strip()

        col_load_btn, _ = st.columns([1.5, 3])
        with col_load_btn:
            if st.button("🚀  Load Document into Studio", type="primary", use_container_width=True):
                if new_text_loaded:
                    st.session_state.original_document_text = new_text_loaded
                    st.session_state.edited_document_text = new_text_loaded
                    st.session_state.document_title = doc_title_input or "Reviewed Document"
                    st.session_state.accepted_issue_ids = set()
                    st.session_state.rejected_issue_ids = set()
                    st.session_state.edit_mode_active = False
                    st.session_state.show_diff_preview = False
                    # Run initial analysis
                    st.rerun()
                else:
                    st.warning("Please provide or upload document text before loading.")

    # Guard: check if text is available
    doc_text = st.session_state.edited_document_text or st.session_state.original_document_text
    orig_doc_text = st.session_state.original_document_text

    if not orig_doc_text:
        render_empty_state(
            icon="📄",
            title="No Document Loaded",
            description="Upload a PDF, DOCX, or TXT file above, paste text, or run a similarity check to start reviewing.",
        )
    else:
        # Run / Refresh Issue Analysis
        sentence_matches = report.get("sentence_matches", []) if report else None
        citation_review = perform_citation_and_reference_review(doc_text)
        analysis_data = analyze_document_issues(
            full_text=doc_text,
            sentence_matches=sentence_matches,
            citation_review=citation_review,
        )
        all_issues = analysis_data["issues"]
        st.session_state.document_issues = all_issues

        # Active issues filter (exclude rejected)
        active_issues = [
            iss for iss in all_issues
            if iss["id"] not in st.session_state.rejected_issue_ids
        ]

        # ── Color Legend ──────────────────────────────────────────────────────
        st.markdown(
            """
            <div class="vt-studio-legend">
                <span style="font-size:0.85rem; font-weight:700; color:#cbd5e1; margin-right:4px;">🎨 Highlight Legend:</span>
                <span class="vt-legend-pill" style="background:rgba(248, 113, 113, 0.2); border:1px solid #ef4444; color:#fca5a5;">🔴 Spelling &amp; Grammar</span>
                <span class="vt-legend-pill" style="background:rgba(251, 146, 60, 0.2); border:1px solid #f97316; color:#fdba74;">🟠 Repeated Sentences</span>
                <span class="vt-legend-pill" style="background:rgba(56, 189, 248, 0.2); border:1px solid #0284c7; color:#7dd3fc;">🔵 Citations &amp; References</span>
                <span class="vt-legend-pill" style="background:rgba(192, 132, 252, 0.2); border:1px solid #a855f7; color:#d8b4fe;">🟣 Potential Similarity</span>
                <span class="vt-legend-pill" style="background:rgba(250, 204, 21, 0.2); border:1px solid #eab308; color:#fde047;">🟡 Clarity &amp; Formatting</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # ── Summary Metrics Bar ────────────────────────────────────────────────
        stats = analysis_data["statistics"]
        counts = analysis_data["counts"]
        diff_info = compute_document_diff(orig_doc_text, doc_text)

        m1, m2, m3, m4, m5, m6 = st.columns(6)
        with m1:
            st.metric("Total Words", f"{stats['word_count']:,}", delta=f"{diff_info['word_delta']} edited" if diff_info['word_delta'] != 0 else None)
        with m2:
            st.metric("Spelling & Grammar", counts.get("spelling", 0) + counts.get("grammar", 0) + counts.get("punctuation", 0))
        with m3:
            st.metric("Repeated Phrases", counts.get("repetition", 0))
        with m4:
            st.metric("Citation Concerns", counts.get("citation", 0))
        with m5:
            st.metric("Similarity Concerns", counts.get("similarity", 0))
        with m6:
            accepted_cnt = len(st.session_state.accepted_issue_ids)
            rejected_cnt = len(st.session_state.rejected_issue_ids)
            st.metric("Accepted / Rejected", f"{accepted_cnt} / {rejected_cnt}")

        st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

        # ── Studio Action Controls Bar ─────────────────────────────────────────
        ctrl_c1, ctrl_c2, ctrl_c3, ctrl_c4, ctrl_c5 = st.columns([1.3, 1.2, 1.3, 1.4, 1.8], gap="small")
        with ctrl_c1:
            edit_toggle_label = "👁️ View Highlighted" if st.session_state.edit_mode_active else "✏️ Edit Document"
            if st.button(edit_toggle_label, use_container_width=True, type="primary" if not st.session_state.edit_mode_active else "secondary"):
                st.session_state.edit_mode_active = not st.session_state.edit_mode_active
                st.rerun()
        with ctrl_c2:
            if st.button("🔄 Undo / Reset", use_container_width=True, help="Revert all unsaved changes back to the original extracted document."):
                st.session_state.edited_document_text = orig_doc_text
                st.session_state.accepted_issue_ids = set()
                st.session_state.rejected_issue_ids = set()
                st.session_state.edit_mode_active = False
                st.session_state.show_diff_preview = False
                st.success("Reverted document to original extracted text.")
                st.rerun()
        with ctrl_c3:
            diff_label = "Hide Comparison" if st.session_state.show_diff_preview else "👁️ Preview Changes"
            if st.button(diff_label, use_container_width=True):
                st.session_state.show_diff_preview = not st.session_state.show_diff_preview
                st.rerun()
        with ctrl_c4:
            if st.button("🔄 Recheck Analysis", use_container_width=True, help="Re-analyze current text to detect remaining or new errors."):
                st.success("Rechecked document analysis against current text!")
                st.rerun()
        with ctrl_c5:
            # Download Selector Popover
            export_format = st.selectbox("Export Format:", ["DOCX (.docx)", "PDF (.pdf)", "Plain Text (.txt)"], label_visibility="collapsed")

        # ── Diff Comparison Modal / Banner ────────────────────────────────────
        if st.session_state.show_diff_preview:
            st.markdown(
                f"""
                <div style="background:#1e293b; border:1px solid #3b82f6; border-radius:10px; padding:18px; margin-bottom:16px;">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
                        <span style="font-weight:700; color:#f8fafc; font-size:1rem;">🔍 Original vs. Corrected Text Comparison</span>
                        <span style="font-size:0.85rem; color:#cbd5e1;">
                            <span style="color:#6ee7b7; font-weight:700;">+{diff_info['additions_count']} additions</span> · 
                            <span style="color:#fca5a5; font-weight:700;">-{diff_info['deletions_count']} deletions</span> · 
                            <span style="color:#fde047;">{diff_info['modifications_count']} modifications</span>
                        </span>
                    </div>
                    <div class="vt-diff-container">
                        {diff_info['diff_html']}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # ── Two-Panel Responsive Layout ───────────────────────────────────────
        left_col, right_col = st.columns([1.1, 1.1], gap="large")

        # ── Left Panel: Original Document Viewer ──────────────────────────────
        with left_col:
            st.markdown(
                """
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                    <span style="font-weight:700; color:#f8fafc; font-size:0.95rem;">📄 Original Document (Extracted Preview)</span>
                    <span style="font-size:0.75rem; background:#334155; color:#cbd5e1; padding:2px 8px; border-radius:4px;">Original Version · Read Only</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Render HTML document with highlights
            highlighted_html = generate_highlighted_document_html(orig_doc_text, all_issues)
            st.markdown(highlighted_html, unsafe_allow_html=True)
            st.caption("ℹ️ Issues are highlighted with category colors. Hover to inspect finding.")

        # ── Right Panel: Review & Editing Workspace ───────────────────────────
        with right_col:
            st.markdown(
                f"""
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                    <span style="font-weight:700; color:#f8fafc; font-size:0.95rem;">✏️ Review &amp; Editing Workspace</span>
                    <span style="font-size:0.75rem; background:#4f46e5; color:#ffffff; padding:2px 8px; border-radius:4px;">{'Editing Active' if st.session_state.edit_mode_active else 'Inspection Mode'}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            if st.session_state.edit_mode_active:
                # Direct in-website document text editing
                st.markdown("<p style='font-size:0.85rem; color:#94a3b8; margin-bottom:6px;'>Edit your document directly below. Click <strong>Save Changes</strong> to preserve edits or <strong>Recheck Analysis</strong> to re-evaluate.</p>", unsafe_allow_html=True)
                edited_content = st.text_area(
                    "Editable Document:",
                    value=st.session_state.edited_document_text,
                    height=520,
                    key="direct_doc_editor",
                    label_visibility="collapsed",
                )
                
                btn_save_col, btn_cancel_col = st.columns([1, 1])
                with btn_save_col:
                    if st.button("💾  Save Changes", type="primary", use_container_width=True):
                        st.session_state.edited_document_text = edited_content
                        st.success("Document changes saved!")
                        st.rerun()
                with btn_cancel_col:
                    if st.button("Cancel Editing", use_container_width=True):
                        st.session_state.edit_mode_active = False
                        st.rerun()
            else:
                # Issue Review & Suggestion Acceptance Mode
                # Category filter
                cat_filter = st.selectbox(
                    "Filter issues by category:",
                    [
                        f"All Categories ({len(active_issues)})",
                        f"Spelling & Grammar ({counts.get('spelling', 0) + counts.get('grammar', 0) + counts.get('punctuation', 0)})",
                        f"Repeated Sentences ({counts.get('repetition', 0)})",
                        f"Citation Issues ({counts.get('citation', 0)})",
                        f"Similarity Concerns ({counts.get('similarity', 0)})",
                        f"Clarity & Formatting ({counts.get('clarity', 0) + counts.get('formatting', 0)})",
                    ],
                )

                selected_cat_key = None
                if "Spelling & Grammar" in cat_filter:
                    filtered_issues = [i for i in active_issues if i["category"] in ("spelling", "grammar", "punctuation")]
                elif "Repeated Sentences" in cat_filter:
                    filtered_issues = [i for i in active_issues if i["category"] == "repetition"]
                elif "Citation Issues" in cat_filter:
                    filtered_issues = [i for i in active_issues if i["category"] == "citation"]
                elif "Similarity Concerns" in cat_filter:
                    filtered_issues = [i for i in active_issues if i["category"] == "similarity"]
                elif "Clarity & Formatting" in cat_filter:
                    filtered_issues = [i for i in active_issues if i["category"] in ("clarity", "formatting")]
                else:
                    filtered_issues = active_issues

                if not filtered_issues:
                    st.markdown(
                        "<div class='vt-callout-success'>🎉 No unresolved issues in this category! Your document meets high quality and originality criteria.</div>",
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(f"<p style='font-size:0.85rem; color:#cbd5e1; margin-bottom:8px;'>Showing <strong>{len(filtered_issues)}</strong> detected issue(s). Accept, reject, or edit each suggestion:</p>", unsafe_allow_html=True)
                    
                    # Display issue cards (limit to first 15 for responsiveness)
                    for iss in filtered_issues[:15]:
                        iss_id = iss["id"]
                        is_accepted = iss_id in st.session_state.accepted_issue_ids
                        cat_label = iss.get("category_label", "Issue")
                        border_col = iss.get("color", "#f87171")
                        sev = iss.get("severity", "Suggestion")
                        badge_bg = "#ef4444" if sev == "Definite Error" else "#f59e0b"

                        st.markdown(
                            f"""
                            <div class="vt-issue-card" style="border-left:4px solid {border_col};">
                                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                                    <span style="font-weight:700; color:#f8fafc; font-size:0.9rem;">{iss_id} · {cat_label}</span>
                                    <span style="font-size:0.75rem; background:{badge_bg}; color:#ffffff; padding:1px 6px; border-radius:3px;">{sev}</span>
                                </div>
                                <div style="font-size:0.85rem; color:#cbd5e1; margin-bottom:4px;">
                                    <strong>Original:</strong> <code style="color:#fca5a5; background:#0f172a; padding:2px 4px; border-radius:3px;">{iss.get('original_text', '')}</code>
                                </div>
                                <div style="font-size:0.85rem; color:#cbd5e1; margin-bottom:6px;">
                                    <strong>Explanation:</strong> {iss.get('explanation', '')}
                                </div>
                                <div style="font-size:0.85rem; color:#6ee7b7; margin-bottom:8px;">
                                    <strong>Suggested Fix:</strong> <code style="color:#6ee7b7; background:#0f172a; padding:2px 4px; border-radius:3px;">{iss.get('suggestion', '')}</code>
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

                        # Action Buttons for this issue
                        ic1, ic2, ic3 = st.columns([1.2, 1.2, 1])
                        with ic1:
                            if st.button("✅ Accept", key=f"btn_accept_{iss_id}", use_container_width=True, disabled=is_accepted):
                                st.session_state.edited_document_text = apply_issue_correction(
                                    st.session_state.edited_document_text,
                                    iss,
                                    iss.get("suggestion", "")
                                )
                                st.session_state.accepted_issue_ids.add(iss_id)
                                st.success(f"Accepted suggestion for {iss_id}!")
                                st.rerun()
                        with ic2:
                            if st.button("❌ Reject", key=f"btn_reject_{iss_id}", use_container_width=True):
                                st.session_state.rejected_issue_ids.add(iss_id)
                                st.rerun()
                        with ic3:
                            if st.button("✏️ Edit", key=f"btn_edit_{iss_id}", use_container_width=True):
                                st.session_state.edit_mode_active = True
                                st.rerun()

        # ── Document Download Bar ──────────────────────────────────────────────
        st.markdown("<hr style='border:none; border-top:1px solid #334155; margin:24px 0 16px;'>", unsafe_allow_html=True)
        st.markdown("<h4 style='color:#f8fafc; margin-bottom:8px;'>📥 Download Corrected Document</h4>", unsafe_allow_html=True)
        st.markdown("<p style='font-size:0.85rem; color:#94a3b8; margin-bottom:14px;'>Download the current version containing all your accepted corrections and manual edits. The original document remains unaltered.</p>", unsafe_allow_html=True)

        d_col1, d_col2, d_col3 = st.columns(3)
        clean_title = re.sub(r'[^\w\-_]', '_', st.session_state.document_title.strip()) or "VeriText_Document"
        
        # 1. DOCX Download
        with d_col1:
            try:
                docx_bytes = export_document_as_docx(st.session_state.edited_document_text, title=st.session_state.document_title)
                st.download_button(
                    "📥  Download as DOCX",
                    data=docx_bytes,
                    file_name=f"VeriText_Reviewed_{clean_title}.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    type="primary",
                    use_container_width=True,
                )
            except Exception as e:
                st.error(f"DOCX export error: {e}")

        # 2. PDF Download
        with d_col2:
            try:
                pdf_bytes = export_document_as_pdf(st.session_state.edited_document_text, title=st.session_state.document_title)
                st.download_button(
                    "📥  Download as PDF",
                    data=pdf_bytes,
                    file_name=f"VeriText_Reviewed_{clean_title}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )
            except Exception as e:
                st.error(f"PDF export error: {e}")

        # 3. Plain Text Download
        with d_col3:
            txt_bytes = export_document_as_txt(st.session_state.edited_document_text)
            st.download_button(
                "📥  Download as TXT",
                data=txt_bytes,
                file_name=f"VeriText_Reviewed_{clean_title}.txt",
                mime="text/plain",
                use_container_width=True,
            )


# ─────────────────────────────────────────────────────────────────────────────
# TAB 2 — ORIGINALITY STUDIO (Bug-Fixed Passage Evaluation)
# ─────────────────────────────────────────────────────────────────────────────
with tab_orig_studio:
    render_section_header(
        "🛠️ Interactive Originality Studio",
        "Select a flagged passage to view evidence, explore guided explanations, and test revisions in real time.",
    )

    if not report:
        render_empty_state(
            icon="🛡️",
            title="No Similarity Report Loaded",
            description="Run a similarity check in New Similarity Check to explore sentence-level comparison evidence against reference materials.",
        )
    else:
        sentence_matches = report.get("sentence_matches", [])
        flagged_sentences = [s for s in sentence_matches if s.get("classification") != "Unmatched"]
        
        if not flagged_sentences:
            st.markdown(
                "<div class='vt-callout-success'>🎉 Excellent! No flagged passages were found in this document. All sentences demonstrate high originality against the evaluated sources.</div>",
                unsafe_allow_html=True,
            )
        else:
            # Passage selection with safe extraction
            flag_options = [
                f"Sentence #{s['submitted_index']+1} [{s['classification']}] — {s['submitted_original'][:50]}…"
                for s in flagged_sentences
            ]
            selected_option = st.selectbox(
                "Choose a passage to examine and improve:",
                flag_options,
                index=0,
                key="orig_studio_sentence_selector"
            )

            # Robust sentence index extraction (Fixes ValueError: invalid literal for int() with base 10: '')
            selected_num = None
            if selected_option:
                match = re.search(r"#(\d+)", selected_option)
                if match:
                    try:
                        selected_num = int(match.group(1)) - 1
                    except (ValueError, TypeError):
                        selected_num = None

            if selected_num is None:
                selected_num = flagged_sentences[0].get("submitted_index", 0)

            sel_sent = next((s for s in sentence_matches if s.get("submitted_index") == selected_num), flagged_sentences[0])

            orig_text  = sel_sent.get("submitted_original", "")
            ref_title  = sel_sent.get("best_ref_title") or "General Literature / Online Candidate"
            ref_text   = sel_sent.get("best_ref_original") or "Source text matching snippet found."
            cat        = sel_sent.get("classification", "Flagged")
            lex_sim    = sel_sent.get("lexical_similarity", 0.0) * 100
            sem_sim    = (sel_sent.get("semantic_similarity") or 0.0) * 100
            flags      = sel_sent.get("flags", [])
            has_cit    = sel_sent.get("has_nearby_citation", False)

            # Evidence Display Card
            st.markdown(
                f"""
                <div style="background:#1e293b; border:1px solid #334155; border-radius:10px; padding:18px; margin-bottom:16px;">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
                        <span style="font-weight:700; color:#f8fafc; font-size:1rem;">📝 Sentence #{selected_num+1} Details</span>
                        <span class="badge-exact" style="font-size:0.8rem;">{cat}</span>
                    </div>
                    <div style="display:flex; gap:24px; font-size:0.85rem; color:#cbd5e1; margin-bottom:4px; flex-wrap:wrap;">
                        <div>📊 <strong>Lexical Overlap:</strong> <span style="color:#f8fafc;">{lex_sim:.1f}%</span></div>
                        <div>🧠 <strong>Semantic Similarity:</strong> <span style="color:#f8fafc;">{sem_sim:.1f}%</span></div>
                        <div>📚 <strong>Source Reference:</strong> <span style="color:#38bdf8;">{ref_title}</span></div>
                        <div>🏷️ <strong>Attribution:</strong> <span style="color:#f8fafc;">{'Cited nearby' if has_cit else '⚠️ No nearby citation'}</span></div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Side-by-side original vs reference
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("<div style='font-size:0.85rem; font-weight:700; color:#f8fafc; margin-bottom:4px;'>📝 Your Original Writing</div>", unsafe_allow_html=True)
                st.markdown(f"<div class='vt-passage-box'>{orig_text}</div>", unsafe_allow_html=True)
            with c2:
                st.markdown(f"<div style='font-size:0.85rem; font-weight:700; color:#f8fafc; margin-bottom:4px;'>📚 Matched Reference: <em style='color:#38bdf8;'>{ref_title}</em></div>", unsafe_allow_html=True)
                st.markdown(f"<div class='vt-passage-box-ref'>{ref_text}</div>", unsafe_allow_html=True)

            st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

            # Guided Assistance Panels
            assistant_mode = st.radio(
                "Select Originality Assistant Tool:",
                [
                    "💡 Explain Finding",
                    "🔍 Understand Source Idea",
                    "🏷️ Suggest Citation Format",
                    "🧠 Develop Original Voice",
                    "✍️ Improve Academic Tone",
                ],
                horizontal=True,
            )

            if assistant_mode == "💡 Explain Finding":
                st.markdown(
                    f"""
                    <div style="background:#0f172a; border-left:4px solid #6366f1; padding:14px 18px; border-radius:0 8px 8px 0; margin:10px 0; border:1px solid #334155; border-left-width:4px;">
                        <div style="font-weight:700; color:#f8fafc; margin-bottom:6px;">💡 Why was this passage flagged?</div>
                        <div style="font-size:0.9rem; color:#cbd5e1; line-height:1.6;">
                            This passage triggered <strong style="color:#f8fafc;">{cat}</strong> because it shares a high concentration of matching phrases or conceptual structure with <em style="color:#38bdf8;">{ref_title}</em>.
                            {' It also lacks an identified in-text citation marker nearby (such as (Author, Year) or numeric footnote).' if not has_cit else ' While a citation pattern was noted, the wording may be too verbatim for an indirect citation.'}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            elif assistant_mode == "🔍 Understand Source Idea":
                ref_words = [w for w in re.findall(r'[a-zA-Z]{4,}', ref_text.lower()) if w not in ("with", "this", "that", "from", "have", "been", "were")]
                keywords = ", ".join(list(dict.fromkeys(ref_words))[:6])
                st.markdown(
                    f"""
                    <div style="background:#0f172a; border-left:4px solid #0284c7; padding:14px 18px; border-radius:0 8px 8px 0; margin:10px 0; border:1px solid #334155; border-left-width:4px;">
                        <div style="font-weight:700; color:#f8fafc; margin-bottom:6px;">🔍 Core Concept in the Source</div>
                        <div style="font-size:0.9rem; color:#cbd5e1; line-height:1.6;">
                            <strong>Key Terms:</strong> <span style="color:#38bdf8;">{keywords}</span><br>
                            The source establishes a premise around these concepts. Rather than tracking the sentence structure of the source, step back:
                            <em>What empirical finding, theoretical claim, or observation is the author conveying?</em>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            elif assistant_mode == "🏷️ Suggest Citation Format":
                safe_source = ref_title.replace(".txt", "").replace(".pdf", "").replace(".docx", "")
                st.markdown(
                    f"""
                    <div style="background:#0f172a; border-left:4px solid #10b981; padding:14px 18px; border-radius:0 8px 8px 0; margin:10px 0; border:1px solid #334155; border-left-width:4px;">
                        <div style="font-weight:700; color:#f8fafc; margin-bottom:8px;">🏷️ Scholarly Citation Guidance</div>
                        <div style="font-size:0.88rem; color:#cbd5e1; line-height:1.7;">
                            If this idea originated from <strong style="color:#f8fafc;">{safe_source}</strong>, cite it appropriately:
                            <ul style="margin-top:6px; margin-bottom:4px;">
                                <li><strong style="color:#f8fafc;">APA (7th ed.):</strong> According to {safe_source} (2023), ... OR ... (Author, 2023, p. 15).</li>
                                <li><strong style="color:#f8fafc;">MLA (9th ed.):</strong> ... ({safe_source} 15).</li>
                                <li><strong style="color:#f8fafc;">IEEE:</strong> ... as demonstrated in prior research [1].</li>
                                <li><strong style="color:#f8fafc;">Chicago (Author-Date):</strong> ... ({safe_source} 2023, 15).</li>
                            </ul>
                            <em>Note: Verify exact publication year and author surnames from your original source document.</em>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            elif assistant_mode == "🧠 Develop Original Voice":
                st.markdown(
                    """
                    <div style="background:#0f172a; border-left:4px solid #8b5cf6; padding:14px 18px; border-radius:0 8px 8px 0; margin:10px 0; border:1px solid #334155; border-left-width:4px;">
                        <div style="font-weight:700; color:#f8fafc; margin-bottom:6px;">🧠 Prompts to Synthesize in Your Own Voice</div>
                        <div style="font-size:0.88rem; color:#cbd5e1; line-height:1.7;">
                            Instead of rewording sentence-by-sentence, answer these questions in your draft:
                            <ol style="margin-top:6px; margin-bottom:0;">
                                <li><strong style="color:#f8fafc;">Critique:</strong> What is your evaluation of this concept? Does it have constraints or counter-examples?</li>
                                <li><strong style="color:#f8fafc;">Relevance:</strong> How does this finding specifically apply to the context of your document?</li>
                                <li><strong style="color:#f8fafc;">Synthesis:</strong> How does this connect to other evidence or theories discussed in your paper?</li>
                            </ol>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            elif assistant_mode == "✍️ Improve Academic Tone":
                st.markdown(
                    """
                    <div style="background:#0f172a; border-left:4px solid #f59e0b; padding:14px 18px; border-radius:0 8px 8px 0; margin:10px 0; border:1px solid #334155; border-left-width:4px;">
                        <div style="font-weight:700; color:#f8fafc; margin-bottom:6px;">✍️ Ethical Academic Tone Advice</div>
                        <div style="font-size:0.88rem; color:#cbd5e1; line-height:1.6;">
                            <strong style="color:#f8fafc;">Avoid Mechanical Thesaurus Replacement:</strong> Swapping isolated words for synonyms while retaining the exact clause structure ("patchwriting") still registers as plagiarism.
                            Instead, restructure the thought entirely: state your primary assertion first, then attribute the supporting evidence to the source.
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            st.markdown("<hr style='border:none;border-top:1px solid #334155; margin:20px 0;'>", unsafe_allow_html=True)

            # ── Interactive Revision & Real-Time Recheck ───────────────────────
            st.markdown("<strong style='color:#f8fafc;'>✍️ Side-by-Side Revision &amp; Instant Recheck</strong>", unsafe_allow_html=True)
            st.markdown("<p style='font-size:0.85rem; color:#94a3b8;'>Draft your revision below and click <strong>Recheck Revised Passage</strong> to verify similarity against the source in real time.</p>", unsafe_allow_html=True)

            current_saved_rev = st.session_state.revisions.get(selected_num, orig_text)
            revised_input = st.text_area(
                "Your Revision:",
                value=current_saved_rev,
                height=100,
                key=f"rev_input_{selected_num}",
            )

            col_b1, col_b2, col_b3 = st.columns([1.5, 1.2, 2])
            with col_b1:
                recheck_clicked = st.button("🔍  Recheck Revised Passage", type="primary", use_container_width=True)
            with col_b2:
                if st.button("💾  Save Revision", use_container_width=True):
                    st.session_state.revisions[selected_num] = revised_input
                    st.session_state.sentence_resolutions[selected_num] = "Rewrote — resolved"
                    st.success("Saved revision and marked as resolved!")
            with col_b3:
                if st.button("🔄  Reset to Original", use_container_width=True):
                    st.session_state.revisions[selected_num] = orig_text
                    st.rerun()

            if recheck_clicked:
                rev_norm = re.sub(r'[^\w\s]', ' ', revised_input.lower()).split()
                ref_norm = re.sub(r'[^\w\s]', ' ', ref_text.lower()).split()

                if not rev_norm or not ref_norm:
                    st.warning("Please enter text in the revision box before rechecking.")
                else:
                    set_rev = set(rev_norm)
                    set_ref = set(ref_norm)
                    inter = set_rev.intersection(set_ref)
                    overlap_pct = (len(inter) / float(len(set_rev))) * 100 if set_rev else 0.0

                    rev_4grams = [" ".join(rev_norm[i:i+4]) for i in range(len(rev_norm)-3)]
                    exact_4g = sum(1 for g in rev_4grams if g in " ".join(ref_norm))

                    if overlap_pct <= 25 and exact_4g == 0:
                        st.markdown(
                            f"""
                            <div class="vt-callout-success">
                                <strong>✅ Significant Differentiation Achieved!</strong><br>
                                Word overlap with reference dropped to <strong>{overlap_pct:.1f}%</strong> (Original was {lex_sim:.1f}%).
                                No verbatim 4-grams detected. Ensure your in-text attribution is intact.
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    elif overlap_pct <= 50 and exact_4g == 0:
                        st.markdown(
                            f"""
                            <div class="vt-callout">
                                <strong>⚠️ Moderate Differentiation ({overlap_pct:.1f}% overlap)</strong><br>
                                Some common vocabulary remains. If you are citing this idea, this degree of paraphrasing is acceptable with a citation marker.
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    else:
                        st.markdown(
                            f"""
                            <div class="vt-callout-warning">
                                <strong>⚠️ Elevated Similarity Remains ({overlap_pct:.1f}% overlap, {exact_4g} verbatim phrases)</strong><br>
                                Try reformulating the sentence structure and explaining the concept using your own original analogy or synthesis.
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )


# ─────────────────────────────────────────────────────────────────────────────
# TAB 3 — ACTION ITEMS & DOMINANT SOURCES
# ─────────────────────────────────────────────────────────────────────────────
with tab_guidance:
    render_section_header("Prioritized Action Items", "Recommended steps based on observed matching evidence.")
    guidance = report.get("review_guidance", {}) if report else {}
    action_items = guidance.get("action_items", [])
    
    if action_items:
        for item in action_items:
            priority = item.get("priority", "Moderate")
            badge_cls = "badge-exact" if priority == "Critical" else ("badge-high" if priority == "High" else "badge-moderate")
            sent_nums = ", ".join(f"#{n}" for n in item.get("sentence_indices", []))
            st.markdown(
                f"""
                <div class="vt-action-card">
                    <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:8px; gap:12px;">
                        <div class="vt-action-card-title">{item.get('title', '')}</div>
                        <span class="{badge_cls}" style="white-space:nowrap;">{priority} priority</span>
                    </div>
                    <div class="vt-action-card-body">{item.get('description', '')}</div>
                    {"<div class='vt-action-card-meta'>Sentences: " + sent_nums + "</div>" if sent_nums else ""}
                </div>
                """,
                unsafe_allow_html=True,
            )
    else:
        st.markdown(
            "<div class='vt-callout-success'>✓ No critical action items. Your draft demonstrates sufficient originality.</div>",
            unsafe_allow_html=True,
        )

    src_recs = guidance.get("source_recommendations", [])
    if src_recs:
        st.markdown("<div style='height:16px;'></div>", unsafe_allow_html=True)
        render_section_header("Sources with Highest Overlap", "Reference sources contributing the greatest volume of similarity.")
        for sr in src_recs:
            st.markdown(
                f"""
                <div class="vt-action-card">
                    <div class="vt-action-card-title">📄 {sr['reference_title']}</div>
                    <div class="vt-action-card-body">{sr['guidance']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


# ─────────────────────────────────────────────────────────────────────────────
# TAB 4 — RESOLUTION TRACKER
# ─────────────────────────────────────────────────────────────────────────────
with tab_tracker:
    render_section_header("Passage Resolution Tracker", "Mark decisions for each flagged sentence and track progress.")
    sentence_matches = report.get("sentence_matches", []) if report else []
    flagged = [s for s in sentence_matches if s.get("classification") != "Unmatched"]
    
    if not flagged:
        st.markdown("<div class='vt-callout-success'>✓ No flagged passages to track.</div>", unsafe_allow_html=True)
    else:
        resolutions = st.session_state.sentence_resolutions
        reviewed_count = sum(1 for f in flagged if resolutions.get(f["submitted_index"], "Needs Review") != "Needs Review")
        pct = reviewed_count / len(flagged)

        st.progress(pct)
        st.caption(f"{reviewed_count} of {len(flagged)} flagged passages reviewed ({pct*100:.0f}%)")

        for f in flagged:
            s_idx = f.get("submitted_index", 0)
            cur = resolutions.get(s_idx, "Needs Review")
            with st.expander(f"Sentence #{s_idx+1} · {f.get('submitted_original', '')[:60]}… — Status: {cur}", expanded=False):
                st.markdown(f"**Text:** {f.get('submitted_original')}")
                st.markdown(f"**Matched Source:** *{f.get('best_ref_title', 'None')}*")
                choice = st.selectbox(
                    "Resolution Status:",
                    ["Needs Review", "Cited — attribution is correct", "Common phrase — no action needed", "Rewrote — resolved"],
                    index=["Needs Review", "Cited — attribution is correct", "Common phrase — no action needed", "Rewrote — resolved"].index(cur) if cur in ["Needs Review", "Cited — attribution is correct", "Common phrase — no action needed", "Rewrote — resolved"] else 0,
                    key=f"tracker_res_{s_idx}",
                )
                resolutions[s_idx] = choice

        unresolved = [
            {"Sentence #": f["submitted_index"]+1, "Text": f["submitted_original"], "Classification": f["classification"]}
            for f in flagged if resolutions.get(f["submitted_index"], "Needs Review") == "Needs Review"
        ]
        if unresolved:
            st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
            st.download_button(
                "📥  Download Unresolved Passages (CSV)",
                data=pd.DataFrame(unresolved).to_csv(index=False),
                file_name="unresolved_passages.csv",
                mime="text/csv",
            )
