# OmniCite AI — Retrieval & Architecture Technical Deep-Dive

## 1. System Architecture Overview

OmniCite AI is a grounded research agent engineered to synthesize multi-document factual insights with verified, claim-level citations while eliminating hallucinations through deterministic grounding validation.

```
                              +--------------------+
                              |  Raw Documents     |
                              | (PDF, MD, CSV, TXT)|
                              +---------+----------+
                                        |
                                        v
                              +--------------------+
                              |  Document Loader   |
                              |  & Semantic Chunker|
                              +---------+----------+
                                        |
                   +--------------------+--------------------+
                   |                                         |
                   v                                         v
         +-------------------+                     +-------------------+
         |   BM25 Lexical    |                     |   Dense Vector    |
         |     Indexer       |                     |    Embedder       |
         +---------+---------+                     +---------+---------+
                   |                                         |
                   +--------------------+--------------------+
                                        |
                                        v
                              +--------------------+
                              |  Hybrid RRF Engine |
                              |  (Reciprocal Rank) |
                              +---------+----------+
                                        |
                                        v
                              +--------------------+
                              | Relevance Gating & |
                              | Negative Refusal   |
                              +---------+----------+
                                        |
                                        v
                              +--------------------+
                              |  Synthesis Engine  |
                              |  (LLM / Offline)   |
                              +---------+----------+
                                        |
                                        v
                              +--------------------+
                              | Citation Validator |
                              | & Grounding Guard  |
                              +--------------------+
```

---

## 2. Ingestion & Semantic Chunking Strategy

### Multi-Format Normalization
The `DocumentLoader` normalizes disparate document types into a unified data structure:
- **PDF**: Extracted page-by-page using `pypdf` with explicit page markers `[Page X]`.
- **Markdown & TXT**: Parsed preserving logical paragraph structures, headers (`#`, `##`), and bullet points.
- **CSV & Tabular**: Structured into row-delimited markdown tables to maintain column-header contextual alignment for each record.

### Sliding-Window Hierarchical Chunking
Standard fixed-character chunking often slices sentences or table rows in half. `SemanticChunker` implements:
1. **Paragraph/Header Boundaries**: Primary splits occur at double-newlines or markdown headers (`#`).
2. **Sentence Preservation**: Paragraphs exceeding `chunk_size` (default: 600 characters) are partitioned strictly at sentence terminators (`.`, `!`, `?`).
3. **Sliding Overlap**: A controlled overlap of 100 characters (`chunk_overlap`) is retained across chunk boundaries to ensure multi-sentence reasoning is never split across retrieval segments.
4. **Deterministic Citation Tags**: Every chunk receives a unique, human-readable citation tag:
   $$\text{Tag} = \text{[Doc: } \text{filename.ext}, \text{ \S} (\text{chunk\_index} + 1) \text{]}$$

---

## 3. Hybrid Retrieval & Score Fusion

Retrieval combines both lexical precision and semantic conceptual generalization.

### 3.1 Lexical Retrieval: BM25Okapi
For exact keyword matching, acronyms (e.g. *GQA, RPO, RTO, PFS, HR, SOC-2*), and specific numerical quantities, BM25Okapi calculates:

$$\text{IDF}(q_i) = \ln \left( \frac{N - n(q_i) + 0.5}{n(q_i) + 0.5} + 1 \right)$$

$$\text{Score}_{\text{BM25}}(D, Q) = \sum_{i=1}^{|Q|} \text{IDF}(q_i) \cdot \frac{f(q_i, D) \cdot (k_1 + 1)}{f(q_i, D) + k_1 \cdot \left(1 - b + b \cdot \frac{|D|}{\text{avgdl}}\right)}$$

Where:
- $k_1 = 1.5$ (term frequency saturation parameter)
- $b = 0.75$ (document length normalization factor)

### 3.2 Dense Semantic Retrieval: Cosine Vector Space
Documents and queries are transformed into normalized vector representations using high-dimensional subword and character n-gram TF-IDF embeddings:

$$\cos(\theta) = \frac{\mathbf{u} \cdot \mathbf{v}}{\|\mathbf{u}\|_2 \|\mathbf{v}\|_2} = \sum_{j=1}^{d} u_j \cdot v_j \quad (\text{for } L_2 \text{-normalized vectors})$$

### 3.3 Reciprocal Rank Fusion (RRF) & Weighted Hybrid Scoring
To merge rankings from BM25 and Dense vector spaces without calibration drift:

$$\text{RRF}(d) = \sum_{m \in \{\text{BM25}, \text{Dense}\}} \frac{w_m}{k_{\text{rrf}} + \text{rank}_m(d)}$$

Where $k_{\text{rrf}} = 60$, $w_{\text{bm25}} = 0.45$, and $w_{\text{dense}} = 0.55$.
The final composite score blends the normalized linear similarity with the reciprocal rank:

$$\text{Composite}(d) = 0.7 \cdot (w_{\text{bm25}} S_{\text{bm25}} + w_{\text{dense}} S_{\text{dense}}) + 0.3 \cdot (k_{\text{rrf}} \cdot \text{RRF}(d))$$

---

## 4. Anti-Hallucination & Refusal Gating

To prevent hallucination when users ask out-of-scope or ungrounded questions (e.g. asking about Tesla sales in an AI/Biopharma corpus):

1. **Entity Coverage Check**: The agent computes the fraction of domain keywords in the query that genuinely appear in the retrieved corpus.
2. **Relevance Threshold Filtering**: Chunks with composite score $< 0.12$ or with zero keyword matches are gated out.
3. **Explicit Refusal Protocol**: If query term coverage $< 30\%$ or if no candidate passages meet the relevance threshold, the agent returns an explicit notice:
   > *"The provided source documents do not contain information regarding '[query]'."*

---

## 5. Post-Synthesis Citation Verification

Every synthesized response undergoes a secondary validation pass by `CitationValidator`:
1. **Citation Parsing**: Regular expressions extract all `[Doc: <name>, §<idx>]` tags.
2. **Context Existence Check**: Verifies that the cited document and section index existed in the retrieved passage context (flags fabricated references).
3. **Token Entailment Overlap**: Computes lexical and n-gram overlap between the claim sentence and the cited source chunk text.
4. **Faithfulness Score**:
   $$\text{Faithfulness} = \frac{\text{Grounded Citations}}{\max(\text{Valid Citations}, 1)}$$
5. **Coverage Score**:
   $$\text{Coverage} = \frac{\text{Cited Claims}}{\max(\text{Total Factual Claims}, 1)}$$
