# VeriText AI — Intelligent Plagiarism & Academic Similarity Analyzer

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%20%7C%203.12%20%7C%203.13-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-purple.svg)](LICENSE)
[![Tests: 57 Passed](https://img.shields.io/badge/Tests-57%20Passed%20(100%25)-brightgreen.svg)](tests/)
[![Offline First](https://img.shields.io/badge/Execution-100%25%20Local%20%26%20Offline-teal.svg)](#)

> **VeriText AI** is a state-of-the-art academic plagiarism and document similarity analyzer developed as a college Artificial Intelligence microproject. It moves beyond simplistic keyword matching to combine **sub-linear TF-IDF vectorization**, **dense neural sentence embeddings**, **heuristic citation proximity modeling**, and a **7-rule forward-chaining symbolic reasoning engine**.

---

## 🌟 Key Features & Academic Novelties

1. **🔥 Novelty 1: Explainable Similarity Heatmap**
   - Sentence-by-sentence visual indicator categorizing text into clear review bands: *Exact Match (Red)*, *Paraphrase Risk (Purple)*, *High Similarity (Amber)*, *Moderate (Blue)*, and *Clear/Unmatched (Green)*.
   - Interactive inspector allowing reviewers to click any sentence to view the exact matching reference source passage and symbolic rule evidence.

2. **🧬 Novelty 2: Citation-Aware Similarity Review**
   - Automatically detects in-text academic citation conventions:
     - Author-Year Parenthetical: `(Vaswani et al., 2017)`
     - Author-Year Narrative: `According to LeCun (2015)`
     - Numbered/Bracketed IEEE styles: `[1]`, `[1, 2]`, `[3-5]`
   - Analyzes proximity window ($w = \pm 1$ sentence) to flag similar passages lacking nearby attribution while avoiding false warnings on properly attributed passages.

3. **📚 Novelty 3: Local SQLite Reference Library**
   - Persistent reference repository stored locally in SQLite (`veritext.db`).
   - Integrated **SHA-256 cryptographic fingerprinting** to intercept and reject duplicate reference document uploads automatically.
   - Full-text search by title, author, or content snippet.

4. **🔍 Novelty 4: Academic Paraphrasing Risk Analyzer**
   - Cross-references sentence-level lexical overlap against dense neural semantic similarity.
   - Specifically flags passages where lexical similarity is low ($\le 45\%$) but semantic conceptual alignment remains elevated ($\ge 72\%$), indicating rewritten synonym substitution.

5. **🤖 Novelty 5: Deterministic AI Review Assistant**
   - 100% offline, evidence-grounded academic reasoning assistant that synthesizes prioritized revision punchlists without requiring paid third-party generative APIs.
   - Identifies high-risk references, highlights attribution gaps, and safely dismisses short transitional boilerplate phrases.

6. **✍️ Novelty 6: Originality Improvement Workspace**
   - Interactive editorial workbench enabling authors to review each flagged sentence, record resolutions (*"Verified Citation"*, *"Common Phrase"*, *"Rewritten"*), and export an unresolved punchlist in CSV format.

---

## 🏗️ Project Architecture & Directory Layout

```
AI-Plagiarism-Detector/
│
├── app.py                         # Main entrypoint: Overview Dashboard & Statistics
├── requirements.txt               # Pinned, tested production dependencies
├── .env.example                   # Environment configuration template
├── .gitignore                     # Git exclusion rules (caches, DBs, models)
├── README.md                      # Comprehensive documentation and setup guide
│
├── plagiarism_engine/             # Core AI & Analytical Subsystem (Decoupled from UI)
│   ├── __init__.py                # Package initialization
│   ├── preprocessing.py           # Normalization, sentence segmentation, tokenization
│   ├── file_extraction.py         # Multi-format ingestion (TXT, PDF, DOCX, SHA-256)
│   ├── sentence_matching.py       # Sentence-level exact and lexical Jaccard matching
│   ├── document_similarity.py     # Document-level TF-IDF n-gram vectorization
│   ├── semantic_analysis.py       # Dense SentenceTransformers embeddings with fallback
│   ├── citation_analysis.py       # Author-Year, bracketed regex, and proximity window
│   ├── rules_engine.py            # 7 forward-chaining symbolic production rules
│   ├── database.py                # SQLite persistence (Library, History, Settings)
│   ├── report_generator.py        # DataFrame creation, CSV, JSON, and rich HTML exports
│   ├── document_review.py         # 8-category document mistake reviewer, span highlighter & exporter
│   ├── online_search.py           # Real web & PDF similarity search (Tavily & Brave)
│   ├── review_assistant.py        # Grounded revision advice & limitation warnings
│   ├── pipeline.py                # Master orchestrator connecting all modules
│   └── ui_common.py               # Dark academic theme CSS and reusable widgets
│
├── pages/                         # Streamlit Multipage Navigation Structure
│   ├── 1_New_Analysis.py          # Document submission & analysis workbench
│   ├── 2_Detailed_Report.py       # Heatmap, paraphrase analyzer & report exports
│   ├── 3_Reference_Library.py     # Persistent reference repository & search
│   ├── 4_Analysis_History.py      # Historical runs, re-opening & privacy controls
│   ├── 5_Review_Assistant.py      # Interactive Document Review Studio & Originality Workspace
│   └── 6_About.py                 # Academic syllabus & CO1–CO5 curriculum mapping
│
├── sample_data/                   # Synthetic Demonstration Documents
│   ├── README.md                  # Dataset descriptions
│   ├── source_paper_ai.txt        # AI & Neural Network reference paper
│   ├── source_paper_ethics.txt    # Academic integrity & peer review reference
│   ├── submitted_exact_copy.txt   # Synthetic submission with verbatim matches
│   ├── submitted_paraphrased.txt  # Synthetic submission with semantic paraphrasing
│   ├── submitted_mixed_assignment.txt # Realistic term paper (exact, cited, paraphrase, original)
│   └── submitted_unrelated.txt    # Botanical photosynthesis text (zero baseline)
│
├── tests/                         # Automated Test Suite (57 Tests, 100% Pass)
│   ├── test_preprocessing.py      # Unicode, segmentation, abbreviations, negations
│   ├── test_file_extraction.py    # Formats, file size thresholds, SHA-256 hashing
│   ├── test_sentence_matching.py  # Exact matching, partial copies, repeated sentences
│   ├── test_document_similarity.py# TF-IDF cosine similarity, multi-reference ranking
│   ├── test_semantic_analysis.py  # Mocked embeddings, score non-inflation, fallback
│   ├── test_citation_analysis.py  # Citation styles, quotes, reference lists & cross-referencing
│   ├── test_document_review.py    # 8-category mistake detection, highlights, diff & exports
│   ├── test_online_search.py      # Dual-provider web & PDF discovery (Tavily & Brave)
│   ├── test_rules_engine.py       # All 7 symbolic IF-THEN rules and document baselines
│   ├── test_database.py           # SQLite CRUD, duplicate prevention, privacy toggle
│   └── test_reports.py            # CSV, JSON, and rich standalone HTML export validation
│
└── docs/                          # Academic Microproject Deliverables
    ├── project_report.md          # Complete college academic project report
    ├── architecture.md            # System architecture with Mermaid diagrams
    ├── test_cases.md              # Detailed test case matrix (TC-01 to TC-37)
    └── viva_questions.md          # 22 oral examination questions and answers
```

---

## 🚀 Quickstart & Installation (Windows PowerShell)

### Step 1: Clone or Navigate to Project Directory
```powershell
cd "c:\Users\DIVYAMPARI R\Documents\AI-Plagiarism-Detector"
```

### Step 2: Ensure Python Environment
VeriText AI runs cleanly on Python 3.10, 3.11, 3.12, or 3.13:
```powershell
& "C:\Users\DIVYAMPARI R\AppData\Local\Programs\Python\Python313\python.exe" --version
```

### Step 3: Install Required Dependencies
```powershell
& "C:\Users\DIVYAMPARI R\AppData\Local\Programs\Python\Python313\python.exe" -m pip install -r requirements.txt
```

### Step 4: Run Automated Tests
Execute the comprehensive test suite verifying all 37 test cases:
```powershell
& "C:\Users\DIVYAMPARI R\AppData\Local\Programs\Python\Python313\python.exe" -m pytest tests/ -v
```

### Step 5: Launch the Web Application
```powershell
& "C:\Users\DIVYAMPARI R\AppData\Local\Programs\Python\Python313\python.exe" -m streamlit run app.py
```
The application will open in your default browser at `http://localhost:8501`.

---

## 🧪 Synthetic Demonstration Walkthrough

To demonstrate the system during college evaluation or viva:

1. **Test Case A: Verbatim Exact Copying**
   - In **New Analysis**, paste `sample_data/submitted_exact_copy.txt` as the submitted text.
   - Upload or paste `sample_data/source_paper_ai.txt` as the reference.
   - Click **Run Plagiarism Analysis**.
   - Navigate to **Detailed Similarity Report** to observe red **Exact Match** pills (100% lexical score) triggering `RULE-01-EXACT`.

2. **Test Case B: Semantic Paraphrase Detection**
   - Paste `sample_data/submitted_paraphrased.txt` as the submitted text.
   - Select `sample_data/source_paper_ai.txt` as reference.
   - Notice that while lexical overlap is low, the **Academic Paraphrasing Risk Analyzer** flags the passages with purple **Paraphrase Risk** pills triggering `RULE-02-PARAPHRASE`.

3. **Test Case C: Mixed Realistic Term Paper**
   - Click the **Load Synthetic Demo Data** button on the analysis page.
   - Compare against both `source_paper_ai.txt` and `source_paper_ethics.txt`.
   - Inspect the sentence-by-sentence heatmap to see how exact matches, cited quotations, and original sentences are transparently differentiated.

4. **Test Case D: Report Exporting**
   - Click **Download Standalone HTML Report** to view a self-contained, printable academic integrity report with audit tables.

---

## 🎓 Academic Curriculum Mapping

| Learning Unit | Concept | Implementation Evidence |
|---|---|---|
| **LU-I: Foundations of AI** | Intelligent Agent Paradigm | Agent pipeline (`pipeline.py`) with percepts, operators, and goal-directed utility. |
| **LU-II: Search Strategies** | Vector Similarity Search | Nearest-neighbor cosine search across candidate embeddings (`sentence_matching.py`). |
| **LU-III: Knowledge Representation** | Structured Fact Modeling | Relational SQLite fact representation with SHA-256 deduplication (`database.py`). |
| **LU-IV: Symbolic Reasoning** | Production Rule Systems | Forward-chaining engine evaluating 7 configurable IF-THEN rules (`rules_engine.py`). |
| **LU-V: Learning & Expert Systems**| NLP & Expert Decision Support| TF-IDF n-grams, dense SentenceTransformers, and deterministic AI Review Assistant (`review_assistant.py`). |

---

## ⚖️ Academic Integrity & System Disclaimers

1. **Decision Support, Not Final Verdict:** VeriText AI calculates mathematical lexical and semantic overlap with configured reference documents. It does not provide definitive legal proof of plagiarism. Scholarly judgment is required to evaluate attribution context.
2. **Local Corpus Scope:** The system compares text solely against reference documents supplied by the user or stored in the local SQLite library; it does not crawl the open internet or paywalled journals.
3. **Scanned Documents:** Native searchable PDFs and Word documents (.docx) are extracted directly. Scanned image PDFs require external OCR before text extraction can occur.
4. **Privacy Assured:** The system executes 100% locally. Student submissions are never transmitted to commercial cloud APIs or third-party servers.

---

## 📄 License
This microproject is licensed under the MIT License.
