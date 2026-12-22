"""Page: New Similarity Check

Guided workflow for submitting a document and comparing it with reference baselines.
Supports pasted text and TXT, PDF, DOCX file uploads.
"""

import streamlit as st
from plagiarism_engine.ui_common import (
    apply_theme,
    render_brand_header,
    render_callout,
    render_empty_state,
    render_sidebar,
)
from plagiarism_engine.file_extraction import extract_document
from plagiarism_engine.preprocessing import validate_text
from plagiarism_engine.database import get_all_references, save_analysis_history, get_setting
from plagiarism_engine.pipeline import run_plagiarism_analysis
from plagiarism_engine.semantic_analysis import is_semantic_available

apply_theme()
render_sidebar("analysis")
render_brand_header(
    page_title="New Similarity Check",
    page_description="Submit your document and compare it against your reference library"
)

# ── Session state defaults ─────────────────────────────────────────────────────
if "sub_title" not in st.session_state:
    st.session_state.sub_title = "My Document"
if "sub_text" not in st.session_state:
    st.session_state.sub_text = ""
if "uploaded_refs" not in st.session_state:
    st.session_state.uploaded_refs = []

# ── Brief instructions ─────────────────────────────────────────────────────────
render_callout(
    "<strong>How this works:</strong> Paste or upload your document, then choose which reference "
    "documents to compare it against. The engine will highlight similar passages and suggest next steps. "
    "Results depend on the documents in your reference library — this tool does not search the internet.",
    kind="info",
)

st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

# ── Step 1: Your Document ──────────────────────────────────────────────────────
st.markdown("<h3 style='color:#f8fafc; margin-bottom:4px;'>📝 Step 1 — Your Document</h3>", unsafe_allow_html=True)
st.markdown("<p style='color:#94a3b8; margin-bottom:16px; font-size:0.9rem;'>Enter a title and upload or paste the text you want to evaluate.</p>", unsafe_allow_html=True)

col_left, col_right = st.columns([1, 1], gap="large")

with col_left:
    doc_title = st.text_input(
        "Document title",
        value=st.session_state.sub_title,
        placeholder="e.g. Research Paper Draft — Chapter 3",
        help="Give your submission a clear title so you can find the report later.",
    )

    input_mode = st.radio(
        "How would you like to provide your text?",
        ["✍️ Paste text", "📤 Upload a file (TXT, PDF, DOCX)"],
        horizontal=True,
    )

    extracted_sub_text = ""
    sub_extraction_warnings = []

    if input_mode == "✍️ Paste text":
        extracted_sub_text = st.text_area(
            "Paste your text here",
            value=st.session_state.sub_text,
            height=260,
            placeholder="Paste your essay, thesis draft, or research paper text here...",
        )
    else:
        uploaded_sub_file = st.file_uploader(
            "Choose a file",
            type=["txt", "pdf", "docx"],
            help="Supported formats: plain text (.txt), PDF (searchable/native), Word (.docx). "
                 "Scanned-image PDFs require OCR software and cannot be read directly.",
        )
        if uploaded_sub_file:
            res = extract_document(uploaded_sub_file.getvalue(), uploaded_sub_file.name)
            if res["success"]:
                extracted_sub_text = res["text"]
                sub_extraction_warnings.extend(res.get("warnings", []))
                st.success(
                    f"✓ Extracted **{len(extracted_sub_text.split()):,} words** from '{uploaded_sub_file.name}'"
                )
            else:
                st.error(f"Could not read this file: {res['error']}")
                if res.get("is_scanned"):
                    render_callout(
                        "<strong>Scanned PDF detected:</strong> This file appears to contain image pages "
                        "rather than searchable text. Please use OCR software to convert it to a text-based "
                        "PDF, or paste the text directly.",
                        kind="warning",
                    )

    # Inline validation
    if extracted_sub_text:
        is_valid, val_msg = validate_text(extracted_sub_text, min_words=5)
        if not is_valid:
            render_callout(f"<strong>Note:</strong> {val_msg}", kind="warning")

    # Demo data
    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    if st.button("📋  Load Sample Assignment (Demo)", use_container_width=False):
        try:
            with open("sample_data/submitted_mixed_assignment.txt", "r", encoding="utf-8") as f:
                st.session_state.sub_text = f.read()
            st.session_state.sub_title = "Sample Term Paper (Demo)"
            st.rerun()
        except Exception as e:
            st.error(f"Could not load sample data: {e}")

# ── Step 2: Reference Documents ───────────────────────────────────────────────
with col_right:
    st.markdown("<h3 style='color:#f8fafc; margin-bottom:4px;'>📚 Step 2 — Reference Documents</h3>", unsafe_allow_html=True)
    st.markdown(
        "<p style='color:#94a3b8; margin-bottom:16px; font-size:0.9rem;'>"
        "Choose which documents to compare against. You can use your saved library, upload files, or paste text."
        "</p>",
        unsafe_allow_html=True,
    )

    ref_tabs = st.tabs(["📚 From My Library", "📤 Upload Files", "✍️ Paste Text"])

    active_references = []

    with ref_tabs[0]:
        saved_refs = get_all_references()
        if saved_refs:
            st.write(f"**{len(saved_refs)}** document(s) in your reference library:")
            for sr in saved_refs:
                chk = st.checkbox(
                    f"**{sr['title']}**  ·  {sr.get('author', 'Unknown')}  ·  {sr.get('word_count', 0):,} words",
                    key=f"lib_ref_{sr['id']}",
                )
                if chk:
                    active_references.append({
                        "id": sr["id"],
                        "title": sr["title"],
                        "text": sr["text_content"],
                    })
        else:
            render_empty_state(
                icon="📚",
                title="Your library is empty",
                description="Add reference documents in the Reference Library, then they will appear here for selection.",
            )
            if st.button("Go to Reference Library →"):
                st.switch_page("pages/3_Reference_Library.py")

    with ref_tabs[1]:
        uploaded_ref_files = st.file_uploader(
            "Upload one or more reference files",
            type=["txt", "pdf", "docx"],
            accept_multiple_files=True,
            key="multi_ref_uploader",
        )
        if uploaded_ref_files:
            for f in uploaded_ref_files:
                r_res = extract_document(f.getvalue(), f.name)
                if r_res["success"] and r_res["text"].strip():
                    active_references.append({
                        "id": None,
                        "title": f.name,
                        "text": r_res["text"],
                    })
                    st.caption(f"✓ '{f.name}' — {len(r_res['text'].split()):,} words")
                else:
                    st.caption(f"⚠️ Could not read '{f.name}': {r_res.get('error')}")

    with ref_tabs[2]:
        pasted_ref_title = st.text_input(
            "Reference title",
            value="Pasted Reference",
            key="pasted_ref_title_input",
        )
        pasted_ref_text = st.text_area(
            "Paste reference text",
            height=140,
            placeholder="Paste the source text here...",
            key="pasted_ref_text_input",
        )
        if pasted_ref_text.strip():
            active_references.append({
                "id": None,
                "title": pasted_ref_title,
                "text": pasted_ref_text,
            })

    # Reference summary
    ref_count = len(active_references)
    ref_color = "#059669" if ref_count > 0 else "#dc2626"
    ref_label = f"{ref_count} reference(s) selected for comparison" if ref_count > 0 else "No references selected — please choose at least one"
    st.markdown(
        f"""
        <div style="background:#f8f9fc; border:1px solid #e2e8f0; border-radius:8px;
                    padding:12px 16px; margin-top:14px; font-size:0.9rem;
                    color:{ref_color}; font-weight:600;">
            {ref_label}
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("<hr style='border:none;border-top:1px solid #e2e8f0; margin:24px 0;'>", unsafe_allow_html=True)

# ── Step 3: Advanced Options ───────────────────────────────────────────────────
with st.expander("⚙️ Advanced Options (optional)", expanded=False):
    st.markdown(
        "<p style='color:#64748b; font-size:0.88rem; margin-bottom:16px;'>"
        "These settings fine-tune how the engine detects paraphrasing. The defaults work well for most documents."
        "</p>",
        unsafe_allow_html=True,
    )
    cfg_col1, cfg_col2, cfg_col3 = st.columns(3)
    with cfg_col1:
        sem_avail, sem_msg = is_semantic_available()
        enable_semantic = st.toggle(
            "Enable semantic (meaning-based) matching",
            value=sem_avail,
            disabled=not sem_avail,
            help="Uses a neural language model to detect paraphrasing even when different words are used.",
        )
        if not sem_avail:
            st.caption(f"Not available: {sem_msg}")
        else:
            st.caption("Detects paraphrasing even when different words are used.")

    with cfg_col2:
        paraphrase_threshold = st.slider(
            "Paraphrase sensitivity",
            min_value=0.50,
            max_value=0.95,
            value=0.72,
            step=0.02,
            help="How similar two passages must be (semantically) before they are flagged as a possible paraphrase.",
        )
        st.caption("Higher = fewer paraphrase flags. Lower = more sensitive.")

    with cfg_col3:
        unattributed_threshold = st.slider(
            "Citation concern threshold",
            min_value=0.50,
            max_value=0.95,
            value=0.65,
            step=0.05,
            help="How similar a passage must be before it is flagged as potentially needing a citation.",
        )
        st.caption("Higher = fewer citation flags. Lower = more sensitive.")

    st.markdown("<hr style='margin:12px 0; border:none; border-top:1px dashed #e2e8f0;'>", unsafe_allow_html=True)
    st.markdown("<strong>🌐 Online Web &amp; PDF Source Matching</strong>", unsafe_allow_html=True)

    from plagiarism_engine.online_search import is_online_search_available
    has_online_key = is_online_search_available()

    on_col1, on_col2 = st.columns(2)
    with on_col1:
        enable_online = st.checkbox(
            "Enable Online Source Check (Brave Web Search)",
            value=has_online_key,
            help="Extracts distinctive excerpts from your document and searches publicly indexed web sources.",
        )
        if not has_online_key:
            st.caption("⚠️ API key not found in environment or secrets. Setup instructions will appear if selected.")
        else:
            st.caption("✅ Authorized search provider configured.")

    with on_col2:
        enable_pdf = st.checkbox(
            "Find Similar Online PDF Documents",
            value=has_online_key,
            disabled=not enable_online,
            help="Queries search engines specifically for matching open PDF documents and candidates.",
        )
        st.caption("Discovers open academic/public PDF candidates matching distinctive passages.")

    st.markdown(
        "<div style='font-size:0.8rem; color:#cbd5e1; background:rgba(99, 102, 241, 0.15); border:1px solid #4338ca; padding:8px 14px; border-radius:6px; margin-top:8px;'>"
        "🔒 <strong>Privacy Note:</strong> Only 2–3 short representative excerpts are sent to the search provider. "
        "Your full document is never uploaded."
        "</div>",
        unsafe_allow_html=True,
    )

# ── Step 4: Run Analysis ───────────────────────────────────────────────────────
st.markdown("<h3 style='color:#f8fafc; margin-bottom:12px;'>⚡ Step 3 — Analyze</h3>", unsafe_allow_html=True)
st.markdown(
    "<p style='color:#94a3b8; margin-bottom:16px; font-size:0.9rem;'>"
    "When you are ready, click the button below. The engine will compare your document sentence-by-sentence "
    "against the selected references and generate a detailed report."
    "</p>",
    unsafe_allow_html=True,
)

btn_col1, btn_col2, _ = st.columns([2, 1, 2])
with btn_col1:
    start_analysis = st.button(
        "🔍  Analyze My Document",
        type="primary",
        use_container_width=True,
    )
with btn_col2:
    if st.button("🔄 Clear form", use_container_width=True):
        st.session_state.sub_text = ""
        st.session_state.sub_title = "My Document"
        st.rerun()

# ── Execute Analysis ───────────────────────────────────────────────────────────
if start_analysis:
    if not extracted_sub_text or not extracted_sub_text.strip():
        st.error(
            "Your document is empty. Please paste some text or upload a file before running the analysis."
        )
    elif len(active_references) == 0:
        render_callout(
            "<strong>No references selected.</strong> Please choose at least one reference document "
            "to compare against. Use the <em>Reference Library</em> to add documents first.",
            kind="warning",
        )
    else:
        with st.spinner(
            "Analyzing your document — comparing passages, computing similarity scores, "
            "and checking citation patterns…"
        ):
            threshold_overrides = {
                "paraphrase_semantic_min": paraphrase_threshold,
                "unattributed_lexical_min": unattributed_threshold,
            }

            report = run_plagiarism_analysis(
                submitted_title=doc_title,
                submitted_text=extracted_sub_text,
                references=active_references,
                enable_semantic=enable_semantic,
                thresholds=threshold_overrides,
                extraction_warnings=sub_extraction_warnings,
                enable_online_search=enable_online,
                enable_pdf_search=enable_pdf,
            )

            # Store in session state
            st.session_state.current_report = report

            # Persist to SQLite history
            save_analysis_history(
                submitted_title=doc_title,
                submitted_sha256=report["summary"]["submitted_sha256"],
                ref_count=len(active_references),
                overall_lexical_similarity=report["summary"]["overall_lexical_similarity"],
                exact_matches_count=report["summary"]["exact_matches"],
                high_sim_count=report["summary"]["high_similarity_matches"],
                paraphrase_risk_count=report["summary"]["paraphrase_risks"],
                citation_concerns_count=report["summary"]["citation_concerns"],
                summary_dict=report["summary"],
                report_dict=report,
            )

        # Success message
        sim_pct = report["summary"]["overall_lexical_similarity"] * 100
        exact    = report["summary"]["exact_matches"]
        para     = report["summary"]["paraphrase_risks"]
        cit      = report["summary"]["citation_concerns"]
        online_info = report.get("online_results", {})
        online_count = online_info.get("summary", {}).get("total_sources_found", 0)
        online_verified = online_info.get("summary", {}).get("verified_matches_count", 0)

        st.success("✅ Analysis complete! Your report is ready.")
        
        online_stat_html = ""
        if enable_online:
            online_stat_html = f"""
            <div>
                <div style="font-size:1.6rem; font-weight:800; color:#38bdf8;">{online_count}</div>
                <div style="font-size:0.8rem; color:#94a3b8;">🌐 Online Sources ({online_verified} verified)</div>
            </div>
            """

        st.markdown(
            f"""
            <div style="background:#1e293b; border:1px solid #334155; border-radius:10px; padding:22px; margin-top:14px;">
                <div style="font-size:0.95rem; font-weight:700; color:#f8fafc; margin-bottom:14px;">📊 Quick Analysis Summary</div>
                <div style="display:flex; gap:32px; flex-wrap:wrap;">
                    <div>
                        <div style="font-size:1.6rem; font-weight:800; color:#818cf8;">{sim_pct:.1f}%</div>
                        <div style="font-size:0.8rem; color:#cbd5e1;">📊 Local Similarity</div>
                    </div>
                    <div>
                        <div style="font-size:1.6rem; font-weight:800; color:#f87171;">{exact}</div>
                        <div style="font-size:0.8rem; color:#cbd5e1;">🎯 Exact Matches</div>
                    </div>
                    <div>
                        <div style="font-size:1.6rem; font-weight:800; color:#c084fc;">{para}</div>
                        <div style="font-size:0.8rem; color:#cbd5e1;">🔄 Paraphrase Risk</div>
                    </div>
                    <div>
                        <div style="font-size:1.6rem; font-weight:800; color:#fbbf24;">{cit}</div>
                        <div style="font-size:0.8rem; color:#cbd5e1;">⚠️ Citation Flags</div>
                    </div>
                    {online_stat_html}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        render_callout(
            "Similarity scores show overlap with your selected references — not the entire internet. "
            "A high score is not proof of plagiarism. Review the matched passages to understand the context.",
            kind="info",
        )

        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
        rc1, rc2 = st.columns(2)
        with rc1:
            if st.button("📄  View Detailed Report", type="primary", use_container_width=True):
                st.switch_page("pages/2_Detailed_Report.py")
        with rc2:
            if st.button("✍️  Open Document Review Studio", use_container_width=True):
                st.switch_page("pages/5_Review_Assistant.py")
