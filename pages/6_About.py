"""Page: How It Works

Plain-English explanation of VeriText AI — what it does, how to interpret results,
what it can and cannot check, and how user data is handled.
Also includes optional technical details for interested users.
"""

import streamlit as st
import pandas as pd
from plagiarism_engine.ui_common import (
    apply_theme,
    render_brand_header,
    render_callout,
    render_section_header,
    render_sidebar,
)

apply_theme()
render_sidebar("about")
render_brand_header(
    page_title="How It Works",
    page_description="Understanding VeriText AI — results, limitations, and data handling",
)

# ── Tabs ───────────────────────────────────────────────────────────────────────
tab_guide, tab_scores, tab_privacy, tab_tech = st.tabs([
    "📖  Guide",
    "📊  Understanding Scores",
    "🔒  Privacy & Data",
    "⚙️  Technical Details",
])

# ─────────────────────────────────────────────────────────────────────────────
# TAB 1 — GUIDE
# ─────────────────────────────────────────────────────────────────────────────
with tab_guide:
    render_section_header("What is VeriText AI?")
    st.markdown(
        """
        VeriText AI is an offline academic similarity analysis tool. It compares the text you submit
        against a set of reference documents that you provide or have saved in your library.

        It identifies passages in your document that closely match the reference documents,
        flags potential citation concerns, and offers suggestions to help improve your writing.

        **What VeriText AI is not:**
        - It is not a plagiarism verdict system. Similarity is not proof of plagiarism.
        - It does not scan the internet, Google Scholar, journal databases, or any external service.
        - It only checks against the documents in your local reference library.
        """
    )

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
    render_section_header("The Analysis Process")

    steps = [
        ("1", "Submit your document",
         "Paste text or upload a TXT, PDF, or DOCX file. Give your document a title."),
        ("2", "Choose reference documents",
         "Select documents from your reference library, upload new references, or paste reference text. "
         "These are the documents your submission will be compared against."),
        ("3", "Run the similarity check",
         "The engine breaks your document into sentences, then compares each sentence against all reference sentences "
         "using text-based similarity (word overlap) and, if available, meaning-based similarity (a local neural model)."),
        ("4", "Review the report",
         "Results show which passages are similar, how similar they are, and whether a nearby citation was detected."),
        ("5", "Improve your writing",
         "Use the Writing Assistant to review suggestions for flagged passages. Accept, reject, or adapt suggestions as you see fit."),
    ]

    for num, title, desc in steps:
        st.markdown(
            f"""
            <div style="display:flex; gap:16px; margin-bottom:16px; align-items:flex-start;">
                <div style="background:#6366f1; color:#ffffff; border-radius:50%; width:30px; height:30px;
                            min-width:30px; display:flex; align-items:center; justify-content:center;
                            font-weight:700; font-size:0.88rem;">{num}</div>
                <div>
                    <div style="font-weight:700; color:#f8fafc; margin-bottom:3px;">{title}</div>
                    <div style="font-size:0.88rem; color:#cbd5e1; line-height:1.5;">{desc}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    render_section_header("🔍 What can it check?")

    can_col, cannot_col = st.columns(2)
    with can_col:
        st.markdown(
            """
            <div style="background:#064e3b; border:1px solid #059669; border-radius:10px; padding:18px;">
                <div style="font-weight:700; color:#34d399; margin-bottom:10px;">✅ What it can check</div>
                <ul style="color:#a7f3d0; font-size:0.88rem; line-height:2; margin:0; padding-left:20px;">
                    <li>Word-for-word text matches with reference documents</li>
                    <li>Passages with high text overlap with references</li>
                    <li>Passages that carry similar meaning (paraphrasing) when the semantic model is available</li>
                    <li>Whether a nearby in-text citation pattern was detected</li>
                    <li>Documents in your local reference library</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with cannot_col:
        st.markdown(
            """
            <div style="background:#450a0a; border:1px solid #dc2626; border-radius:10px; padding:18px;">
                <div style="font-weight:700; color:#f87171; margin-bottom:10px;">❌ What it cannot check</div>
                <ul style="color:#fecaca; font-size:0.88rem; line-height:2; margin:0; padding-left:20px;">
                    <li>Internet sources, websites, or publicly available articles without search API</li>
                    <li>Journal databases, institutional repositories, or paywalled content</li>
                    <li>Documents not in your reference library</li>
                    <li>Whether a passage constitutes academic dishonesty (only a human reviewer can determine that)</li>
                    <li>Whether a citation is formatted correctly in a specific style guide</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

# ─────────────────────────────────────────────────────────────────────────────
# TAB 2 — UNDERSTANDING SCORES
# ─────────────────────────────────────────────────────────────────────────────
with tab_scores:
    render_section_header("📊 How to Interpret the Similarity Score")
    st.markdown(
        """
        The similarity score is a number between 0% and 100% that shows how closely
        your document matches the selected reference documents, based on shared words and phrases.

        **Important:** A high score does not mean plagiarism. A low score does not mean the document
        is entirely original. Context always matters.
        """
    )

    score_data = [
        ("< 35%",  "Low similarity",      "Your document uses substantially different language from the references. Review any flagged passages in context."),
        ("35–65%", "Moderate similarity",  "Some passages are similar. Review flagged sentences — they may need citations, or may be common academic phrasing."),
        ("> 65%",  "High similarity",      "A large portion of your text closely matches reference passages. Careful review is recommended."),
    ]

    for score_range, label, explanation in score_data:
        color = "#f87171" if "High" in label else ("#fbbf24" if "Moderate" in label else "#34d399")
        st.markdown(
            f"""
            <div style="background:#1e293b; border:1px solid #334155; border-radius:10px;
                        padding:16px 20px; margin-bottom:12px; display:flex; gap:20px; align-items:flex-start;">
                <div style="min-width:80px; text-align:center;">
                    <div style="font-size:1.1rem; font-weight:800; color:{color};">{score_range}</div>
                    <div style="font-size:0.75rem; font-weight:600; color:{color};">{label}</div>
                </div>
                <div style="font-size:0.9rem; color:#cbd5e1; line-height:1.6;">{explanation}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    render_section_header("🏷️ What the classification labels mean")

    labels = [
        ("🎯 Exact match",          "badge-exact",      "The sentence is identical to a sentence in a reference document, word for word."),
        ("🔄 Possible paraphrasing","badge-paraphrase", "The sentence uses different words but conveys a very similar meaning to a reference sentence. May need a citation."),
        ("⚠️ High similarity",      "badge-high",        "More than 65% of the words overlap with a reference sentence. Review whether a citation is needed."),
        ("📘 Moderate similarity",  "badge-moderate",    "35–65% word overlap. Common in academic writing — check context to decide if a citation is appropriate."),
        ("✅ Low / No similarity",  "badge-clear",       "This sentence has little or no textual overlap with the reference documents."),
    ]

    for label, badge_cls, explanation in labels:
        st.markdown(
            f"""
            <div style="display:flex; gap:14px; align-items:flex-start; margin-bottom:12px;">
                <span class="{badge_cls}" style="white-space:nowrap; margin-top:2px;">{label}</span>
                <div style="font-size:0.88rem; color:#cbd5e1; line-height:1.55;">{explanation}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    render_callout(
        "<strong>Common reasons for high similarity that are not plagiarism:</strong> "
        "Standard academic phrases (e.g. 'This paper examines…'), technical terminology, "
        "mathematical formulas, properly quoted text, shared methodology descriptions, "
        "and common definitions all produce similarity scores without indicating misconduct.",
        kind="info",
    )

# ─────────────────────────────────────────────────────────────────────────────
# TAB 3 — PRIVACY & DATA
# ─────────────────────────────────────────────────────────────────────────────
with tab_privacy:
    render_section_header("How your data is handled")
    st.markdown(
        """
        VeriText AI is designed to be **fully offline and private**.

        - **No cloud upload.** Your documents are never sent to any server. All analysis runs locally on this computer.
        - **Files are temporary.** Uploaded files are processed in memory during analysis. Raw file content is not written to disk.
        - **Stored analysis data.** A structured summary of each analysis (metrics, matched passages, document hashes) is saved in a local SQLite database file (`veritext.db`) on this computer. This is what powers the *My Reports* history.
        - **SHA-256 fingerprinting.** Reference documents are identified by a cryptographic hash to prevent duplicate uploads. The hash is derived from the text content, not the file.
        - **You control your data.** You can delete individual reports or all history at any time from the *My Reports* page. You can also disable automatic report saving.
        - **No analytics or telemetry.** VeriText AI does not collect usage data, error reports, or any form of telemetry.
        """
    )

    render_callout(
        "<strong>Important:</strong> Because VeriText AI only compares against your local reference library "
        "and does not access the internet, a low similarity score does not confirm that your document is "
        "original relative to all published sources. Always follow your institution's academic integrity guidelines.",
        kind="warning",
    )

# ─────────────────────────────────────────────────────────────────────────────
# TAB 4 — TECHNICAL DETAILS
# ─────────────────────────────────────────────────────────────────────────────
with tab_tech:
    render_section_header("System Architecture & Algorithms")
    st.markdown("For users and instructors who want to understand the underlying methods.")

    with st.expander("Text Similarity (Lexical Analysis)", expanded=False):
        st.markdown(
            r"""
            Text similarity is computed using two complementary methods:

            **1. TF-IDF with Cosine Similarity**
            Each sentence is represented as a weighted term vector. Words that appear frequently
            in many documents receive lower weight; words that are distinctive receive higher weight.
            Cosine similarity measures the angle between two sentence vectors.

            $$\text{TF-IDF}(t, d) = (1 + \log \text{TF}(t, d)) \times \log\!\left(\frac{1 + |D|}{1 + \text{DF}(t, D)}\right) + 1$$

            $$\text{Cosine}(\vec{u}, \vec{v}) = \frac{\vec{u} \cdot \vec{v}}{\|\vec{u}\|_2 \|\vec{v}\|_2}$$

            **2. Jaccard Word and Bigram Overlap**
            Measures the proportion of shared words/word-pairs between two sentences.

            $$J(A, B) = \frac{|A \cap B|}{|A \cup B|}$$

            The final lexical score blends both methods:
            $$\text{Sim}_{\text{lex}} = 0.5 \times J_{\text{unigram}} + 0.5 \times J_{\text{bigram}}$$
            """
        )

    with st.expander("Meaning-Based Similarity (Semantic Analysis)", expanded=False):
        st.markdown(
            """
            When the semantic model is available, each sentence is converted to a 384-dimensional
            vector using **all-MiniLM-L6-v2** (a pre-trained transformer sentence encoder).

            Sentences with high cosine similarity in this space convey similar *meaning*,
            even when completely different words are used. This enables detection of paraphrasing
            that purely text-based methods would miss.

            The model runs fully offline. No text is sent to any API.
            """
        )

    with st.expander("Rule-Based Review Engine (7 Production Rules)", expanded=False):
        rules = [
            ("R1 — Exact Match",         "Flags sentences with 100% text overlap as critical verbatim matches."),
            ("R2 — Paraphrase Risk",      "Flags sentences with high semantic similarity but low text overlap as possible paraphrasing."),
            ("R3 — Missing Attribution", "Flags sentences with high similarity where no in-text citation pattern is detected nearby."),
            ("R4 — Quoted Text",          "Identifies sentences enclosed in quotation marks; checks whether a citation is present."),
            ("R5 — Common Phrase",        "Dismisses very short, high-similarity matches as probable standard academic phrasing."),
            ("R6 — Short Sentence",       "Warns when a sentence is too short (< 15 words) for reliable similarity analysis."),
            ("R7 — No References",        "Advises that no comparison can be performed if no reference documents are selected."),
        ]
        for name, desc in rules:
            st.markdown(f"**{name}:** {desc}")

    with st.expander("Citation Detection", expanded=False):
        st.markdown(
            """
            The citation detector scans each sentence and its immediate neighbours for common
            in-text citation patterns:

            - **Author-year style:** `(Smith, 2020)`, `(Smith & Jones, 2019)`, `Smith (2020)`
            - **Numeric style:** `[1]`, `[1, 2]`, `[3–5]`
            - **Direct quotation markers:** text enclosed in `"…"` or `'…'`

            A nearby citation does not confirm that the attribution is correct or complete —
            it only indicates that a citation pattern was detected in the vicinity.
            """
        )

    with st.expander("Storage & Database", expanded=False):
        st.markdown(
            """
            All persistent data is stored in a single **SQLite** database file (`veritext.db`):

            | Table | Contents |
            |---|---|
            | `reference_library` | Reference documents — title, author, text content, SHA-256 hash, word count, category |
            | `analysis_history` | Past analysis results — metrics, matched passages (JSON), timestamps |
            | `app_settings` | Application preferences — persistence toggle, semantic model preference |

            SHA-256 fingerprinting prevents duplicate reference documents from being stored.
            The full reference text is retained for future comparisons.
            Uploaded submission files are never written to disk.
            """
        )

    with st.expander("AI Syllabus Mapping (Academic Project Context)", expanded=False):
        st.markdown("VeriText AI was developed as an AI microproject. The table below maps each component to the course learning units.")
        co_data = [
            {"Course Outcome": "CO1: AI agents and environment",      "Learning Unit": "LU-I",  "Component": "Pipeline (pipeline.py)",             "Evidence": "Goal-based agent with percept inputs, multi-stage operators, and explainable outputs."},
            {"Course Outcome": "CO2: Search & optimisation",          "Learning Unit": "LU-II", "Component": "Sentence matching (sentence_matching.py)", "Evidence": "Cosine similarity nearest-neighbour search across reference sentence embeddings."},
            {"Course Outcome": "CO3: Knowledge representation",       "Learning Unit": "LU-III","Component": "Database (database.py)",              "Evidence": "Structured evidence facts, SQLite schemas, SHA-256 hashing."},
            {"Course Outcome": "CO4: Rule-based inference",           "Learning Unit": "LU-IV", "Component": "Rules engine (rules_engine.py)",      "Evidence": "7 IF-THEN production rules with configurable thresholds."},
            {"Course Outcome": "CO5: Statistical learning & neural",  "Learning Unit": "LU-V",  "Component": "TF-IDF & Embeddings",                "Evidence": "TF-IDF n-grams + SentenceTransformer dense embeddings."},
        ]
        st.dataframe(pd.DataFrame(co_data), use_container_width=True, hide_index=True)
