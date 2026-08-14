**GitHub Repository URL**: `https://github.com/SaiyadIbrahimN/rooman-ai-challenge`

**Candidate Track**: Junior AI Research Associate (Selection Round)  
**Agent Chosen**: Category 4 — Research Agent (with Citations) [Advanced]  
**Project Name**: OmniCite AI (ScholarAgent)  

---

## 1. Submission Overview & Answers

### Agent One-Liner
> *"OmniCite AI takes complex, multi-domain research questions across an indexed corpus (PDF, MD, CSV, TXT) and produces grounded factual syntheses with verified claim-level citations (`[Doc: <name>, §<chunk_id>]`) and zero-hallucination refusal for out-of-scope queries."*

### Key Features & Innovation
1. **Hybrid RRF Retrieval**: Integrates BM25Okapi Lexical Search with Dense Cosine Semantic Embeddings via Reciprocal Rank Fusion ($k=60$).
2. **Deterministic Claim Anchoring**: Generates granular, verifiable citation tags attached to individual factual claims and statistics.
3. **Anti-Hallucination Refusal Guard**: Automatically gates out-of-scope queries when keyword/semantic coverage is insufficient ($< 30\%$), achieving 100% negative refusal accuracy.
4. **Post-Synthesis Citation Validator**: Cross-checks every claim and cited chunk index against retrieved source context in real time.
5. **Dual Interface**: Rich Terminal CLI (`run_agent.py`) + Modern Glassmorphism Web Dashboard (`http://127.0.0.1:8000`).
6. **Zero-Config Offline Evaluation**: Includes a deterministic offline mock engine alongside Gemini/OpenAI/Groq/Anthropic/Ollama so evaluators can run the full suite immediately with zero API keys required.

---

## 2. Deliverables Mapping

| Challenge Deliverable Requirement | Project Artifact Location |
| :--- | :--- |
| **A question set** | [`data/questions/benchmark_questions.json`](data/questions/benchmark_questions.json) (12 curated questions) |
| **Source documents** | [`data/sources/`](data/sources/) (AI scaling, Quantum computing, Oncology trial PDF/MD, FinTech CSV, Cloud SLA) |
| **Ranked / Cited answers** | [`outputs/benchmark_results.json`](outputs/benchmark_results.json), [`outputs/benchmark_results.md`](outputs/benchmark_results.md), [`outputs/sample_answers/`](outputs/sample_answers/) |
| **Scoring / Retrieval approach note** | [`docs/retrieval_and_architecture.md`](docs/retrieval_and_architecture.md) |
| **Tradeoff notes & limitations** | [`TRADE_OFFS.md`](TRADE_OFFS.md) |
| **Foolproof README & Setup Guide** | [`README.md`](README.md) |
| **Automated Tests** | [`tests/`](tests/) (17 / 17 Pytest Unit & Integration Tests Passed) |

---

## 3. Benchmark Scorecard

- **Citation Faithfulness**: 100.0%
- **Citation Coverage**: 100.0%
- **Negative Refusal Accuracy**: 100.0%
- **Average Latency**: 0.005s
- **Automated Tests**: 17 Passed (0.26s)
