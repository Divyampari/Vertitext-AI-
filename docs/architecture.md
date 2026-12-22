# VeriText AI — System Architecture Specification

## 1. System Overview

**VeriText AI** is an intelligent academic plagiarism and similarity analyzer designed for college-level evaluation of research papers, assignments, and term projects. The architecture adheres to a strict multi-layered intelligent agent design, decoupling presentation, NLP processing, symbolic reasoning, and database persistence.

The system requires **zero cloud dependencies, zero external APIs, and zero paid keys**, providing full local execution with graceful fallback modes.

---

## 2. End-to-End Architectural Diagram

```mermaid
graph TD
    subgraph Client_Inputs ["1. Document Ingestion Layer"]
        In1["Pasted Plaintext"]
        In2["Uploaded TXT / MD"]
        In3["Uploaded PDF (PyMuPDF)"]
        In4["Uploaded DOCX (python-docx)"]
    end

    subgraph Preprocessing_Module ["2. Preprocessing & Normalization Layer"]
        P1["Unicode NFKC Normalization"]
        P2["Abbreviation-Aware Sentence Segmentation"]
        P3["Negation-Preserving Tokenizer"]
        P4["SHA-256 Fingerprint Generator"]
    end

    subgraph Reference_Store ["3. Persistence & Local Library Layer"]
        DB1[("SQLite: reference_library")]
        DB2[("SQLite: analysis_history")]
        DB3[("SQLite: app_settings")]
        Dedupe["SHA-256 Deduplication Gate"]
    end

    subgraph Analytical_AI_Engine ["4. Multi-Layered AI Analytical Engine"]
        subgraph Lexical_Subsystem ["Lexical Subsystem"]
            TF1["TF-IDF N-Gram Vectorizer (1, 2)"]
            JAC["Sentence N-Gram Jaccard Matcher"]
            DOC_SIM["Cosine Document-Level Similarity"]
        end

        subgraph Semantic_Subsystem ["Neural Semantic Subsystem"]
            ST_MOD["Pretrained SentenceTransformer (all-MiniLM-L6-v2)"]
            EMB["Dense Embedding Engine (d=384)"]
            FALLBACK["Graceful Offline Fallback Mode"]
        end

        subgraph Citation_Subsystem ["Attribution Subsystem"]
            CIT_REG["Author-Year & Numbered [n] Regex"]
            QUOTE["Quotation Extractor"]
            PROX["Contextual Citation-Proximity Window"]
        end

        subgraph Symbolic_Rules ["Symbolic Reasoning Subsystem"]
            R_ENG["7 Production IF-THEN Rules"]
            EVID["Evidence & Action Synthesizer"]
        end
    end

    subgraph UI_Presentation ["5. Presentation & UI/UX Layer"]
        DASH["Overview Dashboard"]
        NEW_ANALYSIS["New Analysis Workbench"]
        HEATMAP["Novelty 1: Similarity Heatmap"]
        PARA_RISK["Novelty 4: Paraphrase Risk Analyzer"]
        REV_ASST["Novelty 5: AI Review Assistant"]
        WORKSPACE["Novelty 6: Originality Workspace"]
        REPORTS["Report Exporter (CSV, JSON, HTML)"]
    end

    %% Flows
    Client_Inputs --> Preprocessing_Module
    Preprocessing_Module --> Dedupe
    Dedupe --> DB1
    Preprocessing_Module --> Analytical_AI_Engine
    DB1 -. Candidate Corpus .-> Analytical_AI_Engine

    Analytical_AI_Engine --> DB2
    Analytical_AI_Engine --> UI_Presentation
    DB2 -. Historical Reports .-> UI_Presentation
```

---

## 3. Subsystem Descriptions

### 3.1 Document Ingestion & Extraction Layer
- **Plain Text (`extract_from_txt`):** Decodes UTF-8 and Latin-1 streams safely.
- **PyMuPDF (`extract_from_pdf`):** Extracts text layer page by page. If page count > 0 but extracted text is under 10 characters, raises an **OCR Advisory** preventing silent false negatives.
- **Python-docx (`extract_from_docx`):** Traverses paragraphs and tables without executing embedded macros or active scripts.
- **Deduplication:** Every incoming document is hashed using SHA-256. If an identical document exists in the library, duplicate insertion is rejected.

### 3.2 Preprocessing & Segmentation Layer
- **Unicode Normalization:** Standardizes typographical variations (curly quotes `“`, smart apostrophes `’`, em-dashes `—`, non-breaking spaces `\u00a0`) to standard ASCII representations using Unicode NFKC.
- **Abbreviation Boundary Disambiguation:** Prevents false sentence breaks on honorifics (`Dr.`, `Prof.`, `Mr.`), Latin abbreviations (`et al.`, `e.g.`, `i.e.`), and numeric references (`Fig. 2.`, `Vol. 4.`).
- **Negation Preservation:** Retains critical negation tokens (`not`, `never`, `neither`, `no`, `without`) to ensure sentence semantics are not inverted during lexical stopword filtering.

### 3.3 Multi-Layered AI Analytical Engine
1. **Lexical Subsystem:** Computes TF-IDF cosine similarity between the submitted document and each reference document. Sentence-level matching combines unigram Jaccard (50%) and bigram Jaccard (50%) overlap.
2. **Neural Semantic Subsystem:** Generates normalized dense vectors ($d=384$) using `all-MiniLM-L6-v2`. Computes cosine similarity matrices via dot product. If the neural model cannot be loaded, the system automatically transitions into **Lexical Fallback Mode** without interrupting analysis.
3. **Citation & Attribution Subsystem:** Scans for parenthetical author-year citations `(Author, Year)`, narrative citations `Author (Year)`, IEEE bracketed numbers `[1]`, and quotation marks. Analyzes proximity to determine if matching text lacks nearby attribution.
4. **Symbolic Rule Reasoner:** Evaluates facts against 7 production IF-THEN rules to produce explainable flags:
   - `RULE-01-EXACT`: Verbatim text overlap.
   - `RULE-02-PARAPHRASE`: High semantic similarity ($\ge 72\%$) with low lexical overlap ($\le 45\%$).
   - `RULE-03-UNATTRIBUTED`: Elevated similarity lacking in-text citation within proximity window.
   - `RULE-04-QUOTATION`: Quoted passage matching reference.
   - `RULE-05-BOILERPLATE`: Short transitional academic phrase.
   - `RULE-06-EXTRACTION-WARN`: Scanned PDF or insufficient word count.
   - `RULE-07-NO-REFS`: Zero reference documents configured.

### 3.4 Persistence Layer
- SQLite database (`veritext.db`) manages:
  - `reference_library`: metadata, SHA-256 fingerprints, and extracted text.
  - `analysis_history`: timestamped execution runs, summary metrics, and full JSON audit trails.
  - `app_settings`: user toggles for persistence and semantic models.
- Parameterized SQL queries prevent injection vulnerabilities.

---

## 4. Privacy & Security Architecture
- **In-Memory File Processing:** Uploaded files are processed in memory streams; temporary binary artifacts are not retained.
- **Local Isolation:** No network requests are made during analysis. Student submissions are never transmitted to third-party cloud services.
- **Configurable Retention:** Users can disable report persistence via the privacy toggle, running entirely in volatile session state.
