# VeriText AI — Test Case Specifications and Execution Matrix

## 1. Test Methodology & Execution Summary

The automated test suite for **VeriText AI** is implemented using `pytest` and covers text preprocessing, boundary segmentation, Unicode normalization, document-level TF-IDF similarity, sentence-level matching, neural semantic embeddings (with mocking and offline fallback), citation pattern recognition, symbolic rule evaluation, SQLite persistence, and multi-format report exports.

### Automated Test Execution Results:
- **Test Framework:** `pytest 9.1.1`
- **Total Test Cases Executed:** 37
- **Passed:** 37
- **Failed:** 0
- **Execution Time:** ~2.82 seconds
- **Network Dependency:** 0% (Fully offline, deterministic assertions)

---

## 2. Comprehensive Test Case Matrix

| Test ID | Module Under Test | Test Scenario Description | Input Data | Expected Outcome | Actual Result | Status |
|---|---|---|---|---|---|:---:|
| **TC-01** | `preprocessing` | Normalization of smart quotes, em-dashes, and non-breaking spaces | `“Artificial Intelligence” is ‘game-changer’—indeed\u00a0true.` | Smart quotes converted to `"` and `'`, dash to ` -- `, no `\u00a0` | Normalized ASCII-compatible strings | **PASS** |
| **TC-02** | `preprocessing` | Sentence segmentation with academic abbreviations (`Dr.`, `et al.`, `Fig. 2.`) | `"Dr. Smith et al. presented the results in Fig. 2. The algorithm converged quickly."` | Splits into 2 sentences without false breaks at abbreviations | Preserved abbreviation boundaries cleanly | **PASS** |
| **TC-03** | `preprocessing` | Empty and whitespace-only text handling | `""` and `"   \n\t  "` | Returns empty sentence list `[]` without error | Returned `[]` | **PASS** |
| **TC-04** | `preprocessing` | Critical negation token preservation during tokenization | `"The model did not overfit and will never diverge."` | Tokens `"not"` and `"never"` retained in filtered token list | Negation tokens preserved | **PASS** |
| **TC-05** | `preprocessing` | Text validation rules (empty and sub-threshold word count) | `""` (empty) and `"Hello there"` (<3 words) | Rejects empty and short text with informative warning message | Validation rejected with advisory | **PASS** |
| **TC-06** | `preprocessing` | Unicode accented characters (e.g., German umlauts, French accents) | `"Müller & Söhne investigated naïve Bayes; cost: €500."` | Tokens `"müller"` and `"naïve"` preserved via Unicode regex | Tokens correctly parsed | **PASS** |
| **TC-07** | `file_extraction` | Plaintext (.txt) extraction and SHA-256 fingerprinting | UTF-8 encoded text buffer | Text decoded cleanly; SHA-256 matches cryptographic hash | Extracted text and verified hash | **PASS** |
| **TC-08** | `file_extraction` | Rejection of unsupported executable or legacy formats | `script.exe` and `document.doc` | Rejects file upload with clear format advisory | Informative rejection error returned | **PASS** |
| **TC-09** | `file_extraction` | File size threshold validation | 200-byte file with 100-byte test threshold | Rejects file with size limit exceeded warning | Upload rejected cleanly | **PASS** |
| **TC-10** | `file_extraction` | SHA-256 deterministic hash reproducibility | Identical byte buffers vs altered byte buffer | Identical files yield identical hashes; altered yield unique | Hashes matched strictly | **PASS** |
| **TC-11** | `sentence_matching` | Exact string and token set Jaccard similarity | Identical token sets vs disjoint token sets | Similarity = 1.0 for identical; 0.0 for disjoint | Scores: 1.0 and 0.0 | **PASS** |
| **TC-12** | `sentence_matching` | Minor word change sensitivity (4 of 5 terms overlapping) | `"deep neural network model for classification"` vs `"deep neural network architecture for classification"` | Lexical similarity $\ge 0.55$ and $< 1.0$ | Blended similarity = 0.5715 | **PASS** |
| **TC-13** | `sentence_matching` | Multi-category sentence matching across reference documents | Reference text vs 3 submitted sentences (Exact, Partial, Unmatched) | Correct assignment of `Exact match`, `High similarity`, and `Unmatched` | Categorization verified | **PASS** |
| **TC-14** | `sentence_matching` | Handling repeated sentences in submitted document | Repeated identical sentence occurring twice in submission | Both sentences correctly mapped to reference with exact match flag | Matches mapped with indices | **PASS** |
| **TC-15** | `document_similarity` | Document-level TF-IDF similarity for identical documents | 2 identical multi-sentence paragraphs | TF-IDF Cosine similarity $\ge 0.98$ | Cosine score = 1.0 | **PASS** |
| **TC-16** | `document_similarity` | Document-level TF-IDF similarity for completely unrelated texts | Neural network paragraph vs botanical photosynthesis paragraph | TF-IDF Cosine similarity $< 0.10$ | Cosine score = 0.00 | **PASS** |
| **TC-17** | `document_similarity` | Multi-reference candidate ranking | Submission compared against 2 distinct reference papers | Ranks closest reference higher; generates vocabulary overlap terms | Accurate ranking and top terms | **PASS** |
| **TC-18** | `document_similarity` | Zero reference documents baseline | Submitted text with empty reference list `[]` | Returns 0.0 similarity with clear baseline warning | Handled gracefully | **PASS** |
| **TC-19** | `citation_analysis` | Author-Year parenthetical citation pattern detection | `"Breakthroughs achieved (Vaswani et al., 2017)."` | Detects citation: `(Vaswani et al., 2017)` and assigns type | Detected `Author-Year (Parenthetical)` | **PASS** |
| **TC-20** | `citation_analysis` | Author-Year narrative citation detection | `"According to LeCun (2015), deep networks..."` | Detects citation: `LeCun (2015)` and assigns type | Detected `Author-Year (Narrative)` | **PASS** |
| **TC-21** | `citation_analysis` | Numbered / bracketed IEEE citation detection | `"Convergence accelerated [1, 2]."` | Detects citation: `[1, 2]` and assigns type | Detected `Numbered / Bracketed [n]` | **PASS** |
| **TC-22** | `citation_analysis` | Direct quotation extraction | `The author stated, "academic integrity is fundamental".` | Extracts quoted substring | Quote captured accurately | **PASS** |
| **TC-23** | `citation_analysis` | Citation proximity window evaluation ($w=\pm 1$) | Sentence without direct citation placed adjacent to cited sentence | `has_direct_citation = False`, `has_nearby_citation = True` | Proximity context satisfied | **PASS** |
| **TC-24** | `rules_engine` | Rule 1: Verbatim Exact Overlap trigger | Normalized sentence match = 100% | Fires `RULE-01-EXACT` with Critical severity | Flagged Critical with source action | **PASS** |
| **TC-25** | `rules_engine` | Rule 2: Semantic Paraphrase Risk trigger | Semantic sim = 0.85, Lexical sim = 0.25 | Fires `RULE-02-PARAPHRASE` with High severity | Flagged High Paraphrase Risk | **PASS** |
| **TC-26** | `rules_engine` | Rule 3: Unattributed Similarity trigger | Lexical sim = 0.75 without nearby citation | Fires `RULE-03-UNATTRIBUTED` with High severity | Flagged Missing Attribution | **PASS** |
| **TC-27** | `rules_engine` | Rule 4: Quoted Passage Attribution verification | High match within quotation marks | Fires `RULE-04-QUOTATION` with Info severity | Flagged Quotation Review | **PASS** |
| **TC-28** | `rules_engine` | Rule 5: Common Academic Boilerplate trigger | Short transitional phrase (<6 words) with lexical overlap | Fires `RULE-05-BOILERPLATE` with Low severity | Flagged Dismissable Boilerplate | **PASS** |
| **TC-29** | `rules_engine` | Document-level baseline rule evaluation | Zero references or sub-threshold word count | Fires `RULE-07-NO-REFS` and `RULE-06-INSUFFICIENT-TEXT` | Advisory flags generated | **PASS** |
| **TC-30** | `semantic_analysis`| Graceful fallback when semantic model is disabled | Environment variable `VERITEXT_ENABLE_SEMANTIC_MODEL=false` | Returns `is_available = False` and clean fallback structure | Fallback executed without error | **PASS** |
| **TC-31** | `semantic_analysis`| Isolated semantic matching with mock embedding vectors | Orthogonal vs parallel semantic embedding vectors | Cosine similarity = 1.0 for aligned vectors; 0.0 for orthogonal | Uninflated score precision verified | **PASS** |
| **TC-32** | `database` | Reference CRUD operations in SQLite | Insertion of new academic paper | Stored in `reference_library`, retrievable by ID | Added and fetched successfully | **PASS** |
| **TC-33** | `database` | Reference library search functionality | Query keyword matching content | Returns matching reference records | Search filtered correctly | **PASS** |
| **TC-34** | `database` | SHA-256 duplicate document prevention | Uploading exact duplicate reference text | Rejection of duplicate; returns existing record ID | Duplicate blocked cleanly | **PASS** |
| **TC-35** | `database` | Analysis history persistence and privacy toggle | Save analysis, toggle persistence off, save second analysis | First saved; second suppressed in accordance with privacy toggle | Privacy toggle respected | **PASS** |
| **TC-36** | `database` | Purge entire analysis history | Deletion request on historical entries | All rows purged; returns empty list | History cleared cleanly | **PASS** |
| **TC-37** | `reports` | Multi-format report export generation | Complete structured analysis report dictionary | Generates valid CSV, valid JSON, and standalone HTML | All 3 export formats verified | **PASS** |

---

## 3. Synthetic Benchmark Datasets

The test suite is accompanied by 6 synthetic demonstration documents located in `sample_data/`:
1. `source_paper_ai.txt`: Reference paper on Deep Learning and Transformer Architectures.
2. `source_paper_ethics.txt`: Reference paper on Academic Integrity and Peer Review.
3. `submitted_exact_copy.txt`: Demonstrates verbatim sentence matching.
4. `submitted_paraphrased.txt`: Demonstrates semantic concept matching where vocabulary has been swapped for synonyms.
5. `submitted_mixed_assignment.txt`: Demonstrates a realistic term paper with exact matches, cited quotes, unreferenced paraphrasing, and original thesis sentences.
6. `submitted_unrelated.txt`: Demonstrates zero/low false-positive baseline with an agricultural botany document.
