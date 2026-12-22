# VeriText AI — Viva Voce Examination Questions & Answers

This document provides 22 comprehensive, technically rigorous questions and answers prepared for project viva voce, oral defense, and academic evaluations.

---

### Q1: What is the fundamental distinction between "document similarity" and "proven plagiarism"?
**Answer:** Document similarity is an objective, mathematical metric quantifying lexical or semantic overlap between two texts using vector spaces, n-gram intersections, or neural embeddings. Plagiarism, conversely, is an ethical and scholarly transgression defined by the unacknowledged appropriation of another person's intellectual work. Similar text may be completely legitimate—such as accurately attributed direct quotations, standard domain terminology, mathematical definitions, or independent co-discovery. Therefore, VeriText AI calculates similarity scores to support human evaluation rather than asserting definitive legal or academic accusations.

---

### Q2: How does TF-IDF feature extraction work in VeriText AI?
**Answer:** Term Frequency-Inverse Document Frequency (TF-IDF) evaluates the importance of a term $t$ within a document $d$ relative to a reference corpus $D$:
$$\text{TF-IDF}(t, d, D) = (1 + \log \text{TF}(t, d)) \times \log\left(\frac{1 + |D|}{1 + \text{DF}(t, D)}\right) + 1$$
In VeriText AI, we apply sub-linear term frequency scaling and unigram + bigram ranges (`ngram_range=(1, 2)`). This assigns lower weights to ubiquitous transitional words and higher weights to distinctive technical terms, enabling discriminative lexical document-level cosine similarity calculations.

---

### Q3: Why does pure lexical similarity fail to detect sophisticated academic paraphrasing?
**Answer:** Lexical metrics (such as Jaccard index, Levenshtein edit distance, and n-gram overlap) rely strictly on surface vocabulary matching. When an author rewrites a sentence by replacing verbs and nouns with synonyms and altering active/passive syntactic voice, the surface token overlap drops precipitously, often below standard detection thresholds. Pure lexical matching cannot capture the underlying semantic equivalence of different words that share identical conceptual meanings.

---

### Q4: How does VeriText AI solve the paraphrasing detection challenge?
**Answer:** VeriText AI integrates **dense neural sentence embeddings** via SentenceTransformers (`all-MiniLM-L6-v2`). The model maps sentences into a continuous 384-dimensional latent semantic space where vectors of semantically synonymous sentences cluster closely together regardless of specific vocabulary choices. By cross-referencing semantic similarity against lexical overlap, our **Academic Paraphrasing Risk Analyzer** specifically flags passages where lexical similarity is low ($\le 45\%$) but semantic similarity remains high ($\ge 72\%$).

---

### Q5: What is the mathematical formulation of Cosine Similarity used in the engine?
**Answer:** Given two dense embedding vectors $\vec{u}$ and $\vec{v}$:
$$\text{CosineSimilarity}(\vec{u}, \vec{v}) = \frac{\vec{u} \cdot \vec{v}}{\|\vec{u}\|_2 \|\vec{v}\|_2} = \frac{\sum_{i=1}^{n} u_i v_i}{\sqrt{\sum_{i=1}^{n} u_i^2} \sqrt{\sum_{i=1}^{n} v_i^2}}$$
Because our embedding pipeline pre-normalizes vectors to unit $L_2$ norm ($\|\vec{u}\|_2 = 1$), cosine similarity simplifies directly to the inner product $\vec{u} \cdot \vec{v}$, which allows rapid vectorized matrix multiplication via NumPy (`np.dot(sub_embeds, ref_embeds.T)`).

---

### Q6: Why must similarity scores avoid artificial inflation?
**Answer:** In some unprincipled similarity tools, arbitrary sigmoid or exponential curves are applied to make low similarity scores appear elevated to alarm users. In VeriText AI, similarity calculations represent mathematically uninflated cosine and Jaccard measurements. Orthogonal, unrelated passages evaluate near zero ($0.0 \pm 0.05$). This guarantees statistical validity, preserves academic objectivity, and prevents false-positive accusations.

---

### Q7: Why are negation words like "not" and "never" strictly preserved during preprocessing?
**Answer:** Standard stopword removal lists frequently strip common auxiliary words such as "not", "no", "never", "neither", and "without". If stripped, the statement *"The algorithm does not converge on non-convex topologies"* would reduce to *"algorithm converge non-convex topologies"*, matching an opposing paper stating *"The algorithm converges on non-convex topologies"*. Preserving negations prevents semantic inversion and erroneous match classifications.

---

### Q8: How does the sentence boundary segmenter avoid breaking on academic abbreviations?
**Answer:** Standard period-based regex breaks on every `.` followed by whitespace and a capitalized word, which ruins academic text containing honorifics (`Dr. Smith`), Latin abbreviations (`Vaswani et al. demonstrated`), or numbered figures (`in Fig. 2.`). VeriText AI employs a specialized lookbehind disambiguator that checks the token immediately preceding the punctuation match against a curated vocabulary of academic abbreviations (`COMMON_ABBREVIATIONS`) and single-letter initials, skipping candidate boundaries that are structural abbreviations.

---

### Q9: What is the role of the Symbolic Rule Reasoning Engine?
**Answer:** The symbolic rule engine implements 7 production IF-THEN rules that bridge raw mathematical metrics and explainable human judgment:
1. `RULE-01-EXACT`: Identifies 100% verbatim overlap requiring quotation review.
2. `RULE-02-PARAPHRASE`: Flags high semantic similarity with low lexical overlap.
3. `RULE-03-UNATTRIBUTED`: Identifies matching text lacking nearby citations.
4. `RULE-04-QUOTATION`: Validates that quoted matches possess source citations.
5. `RULE-05-BOILERPLATE`: Categorizes short formulaic phrases (<6 words) as dismissable.
6. `RULE-06-INSUFFICIENT-TEXT`: Advises when document length is too brief for statistical confidence.
7. `RULE-07-NO-REFS`: Alerts that reference documents must be configured for comparison.

---

### Q10: How does the Citation Proximity Window work?
**Answer:** Academic citations are rarely appended to every individual sentence in a cited paragraph; authors typically introduce an idea and place the citation at the conclusion of the sentence or in the immediately preceding/following sentence. VeriText AI analyzes a context window ($w = \pm 1$ sentence). If sentence $i$ exhibits high similarity, the engine checks whether sentence $i-1$, $i$, or $i+1$ contains an author-year citation or bracketed reference. If found, it avoids generating an erroneous "Unattributed Similarity" flag.

---

### Q11: How does SHA-256 fingerprinting prevent duplicate library uploads?
**Answer:** Before inserting a document into the SQLite `reference_library`, the raw text content is digested using the SHA-256 cryptographic hash function, generating a unique 64-character hexadecimal fingerprint. A unique database index on the `sha256` column ensures that if an identical document is uploaded under a modified filename, the duplicate is intercepted and linked to the existing record without redundant storage.

---

### Q12: What happens when a user uploads a scanned PDF with no extractable text?
**Answer:** In standard PDF extractors, scanned image documents silently yield an empty string, leading naïve plagiarism tools to report 0% similarity (a dangerous false negative). VeriText AI inspects the page count against the extracted character length. If a PDF contains pages but negligible extractable text, the system explicitly raises an **OCR Advisory Warning**, informing the reviewer that Optical Character Recognition is required before similarity evaluation can occur.

---

### Q13: How does the offline fallback mode function if neural models cannot be loaded?
**Answer:** If `sentence-transformers` is not installed or network access is restricted, `get_embedding_model()` catches the exception gracefully, logs an explanatory advisory, and sets `is_available = False`. The analysis pipeline automatically transitions into **Lexical Fallback Mode**, completing full TF-IDF and n-gram sentence matching without crashing or blocking the user interface.

---

### Q14: How does VeriText AI align with Learning Unit I (Foundations of AI)?
**Answer:** The system is formulated as an **Intelligent Goal-Based Agent**:
- **Percepts:** Submitted text stream, candidate reference documents, configurable thresholds.
- **Agent Program:** Sequential execution of text normalization, vectorization, semantic inference, heuristic citation extraction, and rule evaluation.
- **Actuators / Actions:** Generating similarity matrices, firing rule flags, synthesizing review recommendations, rendering the heatmap.
- **Environment:** Academic submission corpus (discrete, deterministic, static during evaluation).

---

### Q15: How does candidate sentence matching relate to Search in Learning Unit II?
**Answer:** Finding closest matching reference passages is formulated as a **Nearest-Neighbor Search problem** in $d$-dimensional continuous space:
$$\text{BestMatch}(s_i) = \arg\max_{r_j \in R} \text{Sim}(s_i, r_j)$$
Rather than performing blind exhaustive string comparisons, the system searches the reference sentence matrix efficiently using vectorized dot products and threshold pruning.

---

### Q16: How are facts represented for symbolic reasoning in Learning Unit III?
**Answer:** Facts are formalized as structured predicate tuples:
$$\text{Fact}(\text{SentenceID}=i, \text{Sim}_{\text{lex}}=0.25, \text{Sim}_{\text{sem}}=0.85, \text{CitedNearby}=\text{False}, \text{Quoted}=\text{False})$$
These structured facts serve as the working memory for the forward-chaining production rules engine.

---

### Q17: How does VeriText AI implement Expert Systems in Learning Unit V?
**Answer:** The **AI Review Assistant** acts as a deterministic expert decision-support system. It integrates domain knowledge from academic integrity guidelines (e.g., IEEE, APA, ACM) into template-driven inference rules that synthesize prioritized revision items, identify reference clusters, and advise on citation health without relying on hallucination-prone generative APIs.

---

### Q18: What is the computational time complexity of the comparison engine?
**Answer:** For a submitted document with $M$ sentences and reference corpora totaling $N$ sentences:
1. Sentence segmentation & normalization: $O(M + N)$ linear time.
2. TF-IDF vectorization: $O(V \cdot (M + N))$ where $V$ is vocabulary size.
3. Dense embedding generation: $O(M + N)$ forward passes through MiniLM.
4. Cosine similarity matrix multiplication: $O(M \cdot N \cdot d)$ where $d=384$.
For typical academic papers ($M, N \approx 100\text{--}500$), computation completes in under 2 seconds.

---

### Q19: Why does VeriText AI avoid reporting a single composite "Plagiarism Percentage"?
**Answer:** Commercial tools often produce a single aggregated number (e.g. "34% Plagiarism") that misleads evaluators by conflating 34% exact copied text with 34% cited quotations or common vocabulary. VeriText AI intentionally presents **Peak Lexical Similarity**, **Verbatim Sentence Count**, **Paraphrase Risk Count**, and **Citation Concern Count** as separate, explainable dimensions.

---

### Q20: How does the system ensure student privacy and data security?
**Answer:**
1. **Zero External API Calls:** Document content is processed 100% on the local host machine.
2. **Ephemeral Upload Handling:** Uploaded file streams are extracted in memory and not written to permanent disk storage.
3. **Configurable Retention:** The user can disable report history persistence in SQLite with a single toggle, ensuring volatile in-memory-only execution.

---

### Q21: What are the primary technical limitations of VeriText AI?
**Answer:**
1. The tool searches only against documents supplied by the user or stored in the local SQLite library; it does not crawl the open web or paywalled indexing services.
2. Scanned image PDFs require external OCR before text extraction can occur.
3. Citation pattern recognition is regex-heuristic and may miss unusual or non-standard citation formats.
4. Highly specialized mathematical equations and inline diagrams are omitted from plain-text comparison.

---

### Q22: How can this microproject be extended in future academic work?
**Answer:**
1. Integration of lightweight local OCR (e.g. Tesseract) directly into the PDF pipeline.
2. Cross-lingual semantic similarity using multilingual sentence transformers (e.g., `paraphrase-multilingual-MiniLM-L12-v2`).
3. Graph-based citation network analysis verifying whether cited reference authors exist in academic metadata databases (Crossref / Semantic Scholar APIs).
4. Code plagiarism analysis utilizing Abstract Syntax Tree (AST) parsing for programming assignments.
