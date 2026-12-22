"""Page: Reference Library

Add, search, and manage reference documents for future similarity checks.
SHA-256 fingerprinting automatically prevents duplicate uploads.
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
    add_reference,
    get_all_references,
    search_references,
    delete_reference,
    get_reference_by_id,
)
from plagiarism_engine.file_extraction import extract_document

apply_theme()
render_sidebar("library")
render_brand_header(
    page_title="Reference Library",
    page_description="Add and manage the documents used for similarity comparison",
)

# ── Intro callout ─────────────────────────────────────────────────────────────
render_callout(
    "<strong>What is the Reference Library?</strong> Documents you add here are stored locally "
    "and used as the baseline for future similarity checks. Adding more relevant references "
    "produces more meaningful results. "
    "This library does <em>not</em> search the internet or access external databases.",
    kind="info",
)

# ── Main tabs ─────────────────────────────────────────────────────────────────
tab_browse, tab_add = st.tabs(["📚  Browse & Search", "➕  Add a Reference Document"])

# ─────────────────────────────────────────────────────────────────────────────
# TAB 1 — BROWSE & SEARCH
# ─────────────────────────────────────────────────────────────────────────────
with tab_browse:
    search_c1, search_c2 = st.columns([3, 1])
    with search_c1:
        search_query = st.text_input(
            "Search by title, author, or content",
            placeholder="e.g. machine learning, Smith 2022…",
            label_visibility="collapsed",
        )
    with search_c2:
        category_filter = st.selectbox(
            "Category",
            ["All Categories", "Academic", "Textbook", "Article", "Student Work", "General"],
        )

    refs = search_references(search_query) if search_query.strip() else get_all_references()
    if category_filter != "All Categories":
        refs = [r for r in refs if r.get("category") == category_filter]

    st.markdown(
        f"<p style='color:#94a3b8; font-size:0.88rem; margin-bottom:14px;'>"
        f"📚 Showing <strong style='color:#f8fafc;'>{len(refs)}</strong> reference document(s)</p>",
        unsafe_allow_html=True,
    )

    if refs:
        for r in refs:
            with st.expander(
                f"📄 {r['title']}  ·  ✍️ {r.get('author', 'Unknown')}  ·  📊 {r.get('word_count', 0):,} words",
                expanded=False,
            ):
                r_c1, r_c2 = st.columns([3, 1])
                with r_c1:
                    st.markdown(
                        f"<p style='font-size:0.85rem; color:#94a3b8; margin:0 0 8px 0;'>"
                        f"🏷️ <strong>Category:</strong> <span style='color:#f8fafc;'>{r.get('category', '—')}</span> &nbsp;|&nbsp; "
                        f"🕒 <strong>Added:</strong> <span style='color:#f8fafc;'>{r.get('created_at', '—')[:16]}</span></p>",
                        unsafe_allow_html=True,
                    )
                    preview = r.get("text_content", "")
                    st.text_area(
                        "Document preview (first 1200 characters)",
                        value=preview[:1200] + ("…" if len(preview) > 1200 else ""),
                        height=160,
                        disabled=True,
                        key=f"prev_{r['id']}",
                        label_visibility="collapsed",
                    )

                with r_c2:
                    confirm_key = f"del_confirm_{r['id']}"
                    if st.button(
                        "Remove document",
                        key=f"del_btn_{r['id']}",
                        type="secondary",
                        use_container_width=True,
                    ):
                        st.session_state[confirm_key] = True

                    if st.session_state.get(confirm_key, False):
                        st.warning(f"Remove **{r['title']}** from your library?")
                        dc1, dc2 = st.columns(2)
                        with dc1:
                            if st.button("Yes, remove", key=f"yes_del_{r['id']}", type="primary", use_container_width=True):
                                delete_reference(r["id"])
                                st.session_state[confirm_key] = False
                                st.success("Document removed.")
                                st.rerun()
                        with dc2:
                            if st.button("Cancel", key=f"no_del_{r['id']}", use_container_width=True):
                                st.session_state[confirm_key] = False
                                st.rerun()
    else:
        if search_query.strip():
            render_empty_state(
                icon="🔍",
                title="No results found",
                description=f'No documents matched \"{search_query}\". Try a different search term.',
            )
        else:
            render_empty_state(
                icon="📚",
                title="Your library is empty",
                description="Use the 'Add a Reference Document' tab to add documents. "
                             "Future similarity checks will compare against them.",
            )

# ─────────────────────────────────────────────────────────────────────────────
# TAB 2 — ADD NEW REFERENCE
# ─────────────────────────────────────────────────────────────────────────────
with tab_add:
    render_section_header(
        "Add a Reference Document",
        "Provide a document title and its text. The system uses SHA-256 fingerprinting "
        "to automatically prevent duplicate uploads.",
    )

    add_method = st.radio(
        "How would you like to provide the document?",
        ["Paste text", "Upload a file (TXT, PDF, DOCX)"],
        horizontal=True,
    )

    add_c1, add_c2 = st.columns([2, 1])
    with add_c1:
        add_title  = st.text_input("Document title *", placeholder="e.g. Attention Is All You Need (Vaswani et al., 2017)")
    with add_c2:
        add_author = st.text_input("Author(s)", placeholder="e.g. Vaswani et al.")

    add_category = st.selectbox("Category", ["Academic", "Textbook", "Article", "Student Work", "General"])

    extracted_ref_content = ""

    if add_method == "Paste text":
        extracted_ref_content = st.text_area(
            "Reference text *",
            height=220,
            placeholder="Paste the content of the reference document here…",
        )
    else:
        uploaded_file = st.file_uploader(
            "Choose a file",
            type=["txt", "pdf", "docx"],
            key="add_ref_file",
        )
        if uploaded_file:
            res = extract_document(uploaded_file.getvalue(), uploaded_file.name)
            if res["success"]:
                extracted_ref_content = res["text"]
                st.success(f"✓ Extracted {len(extracted_ref_content.split()):,} words from '{uploaded_file.name}'")
                if not add_title.strip():
                    add_title = uploaded_file.name
            else:
                st.error(f"Could not read this file: {res['error']}")

    word_count = len(extracted_ref_content.split()) if extracted_ref_content.strip() else 0
    if word_count > 0:
        st.caption(f"Document length: {word_count:,} words")

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    if st.button("💾  Save to Library", type="primary"):
        if not add_title.strip():
            st.error("Please provide a document title.")
        elif not extracted_ref_content.strip():
            st.error("Document content cannot be empty.")
        else:
            ok, msg, new_id = add_reference(
                title=add_title,
                text_content=extracted_ref_content,
                author=add_author,
                category=add_category,
            )
            if ok:
                st.success(f"✅ {msg} The document is now available for future similarity checks.")
                st.rerun()
            else:
                render_callout(f"<strong>Not saved:</strong> {msg}", kind="warning")
