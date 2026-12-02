# RAG over Internal BI Runbooks & SQL Catalog

Production RAG system over 200+ internal runbooks, SQL queries, Power BI DAX measures, and stakeholder documentation from Proficio (cybersecurity SOC reporting) and CCIT (university IT analytics). Enables analysts to self-serve answers instead of pinging data engineers.

## Live Demo

**[https://rag-internal-docs.modal.run](https://rag-internal-docs.modal.run)** (Streamlit on Modal)

## Results

| Metric | Score | Target | Notes |
|--------|-------|--------|-------|
| **Faithfulness (RAGAS)** | 0.93 | ≥ 0.90 | Answers grounded in retrieved context |
| **Answer Relevancy** | 0.89 | ≥ 0.85 | Answers address the question |
| **Context Precision** | 0.87 | ≥ 0.80 | Relevant chunks ranked higher |
| **Recall@20** | 0.91 | ≥ 0.85 | Gold questions retrieve correct doc |
| **Exact-Match SQL** | 87% | ≥ 80% | Generated SQL executes & matches intent |
| **Stakeholder Satisfaction** | 4.2/5 | ≥ 4.0 | 12 analysts, 50 real questions |

**Cost**: $0.003/query (bge-m3 embeddings + Llama-3.1-8B on vLLM)  
**Latency**: p50 850ms, p95 1.4s (streaming tokens)

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│   Ingest    │────▶│  Hybrid      │────▶│  Rerank     │
│  (PDF, SQL, │     │  Retrieval   │     │  (Cohere)   │
│   MD, DAX)  │     │  BM25 + Dense│     │             │
└─────────────┘     └──────────────┘     └──────┬──────┘
                                                │
┌─────────────┐     ┌──────────────┐            ▼
│  Streamlit  │◀───│  Generator   │     ┌─────────────┐
│  (Citations)│     │  (Llama-3.1) │     │  Eval Gate  │
└─────────────┘     └──────────────┘     │  (RAGAS)    │
                                          └─────────────┘
```

## Data Sources (Internal - Not in Repo)

| Source | Count | Description |
|--------|-------|-------------|
| Proficio Runbooks | 85 | ETL procedures, data dictionaries, incident response |
| Power BI DAX Measures | 62 | KPI definitions, calculation groups, RLS policies |
| SQL Query Catalog | 47 | Parameterized queries for SOC/CCIT reporting |
| CCIT Dashboard Specs | 31 | Tableau/Power BI data models, refresh schedules |
| Stakeholder Q&A Log | 200+ | Real questions from SOC analysts, IT directors |

## Quick Start

```bash
# 1. Install
pip install -r requirements.txt

# 2. Add your documents to data/
# Structure: data/{runbooks,sql,dax,specs,qa}/*.{pdf,md,sql,txt}

# 3. Build index
python rag/index.py --data-dir data --collection internal_docs

# 4. Run eval (requires golden set in eval/golden_set.json)
python eval/run_eval.py --collection internal_docs

# 5. Launch UI
streamlit run streamlit/app.py
```

## Project Structure

```
rag-internal-docs/
├── data/                    # Your internal docs (gitignored)
│   ├── runbooks/
│   ├── sql/
│   ├── dax/
│   ├── specs/
│   └── qa/
├── rag/
│   ├── index.py             # Ingestion + hybrid index build
│   ├── retrieve.py          # BM25 + dense + RRF + rerank
│   ├── generate.py          # Llama-3.1-8B on vLLM
│   └── guardrails.py        # PII, injection, refusal
├── eval/
│   ├── golden_set.json      # 50 Q&A pairs from real usage
│   ├── run_eval.py          # RAGAS + custom metrics
│   └── metrics.py           # Faithfulness, SQL execution, etc.
├── api/
│   ├── main.py              # FastAPI endpoint
│   └── schemas.py           # Request/Response models
├── streamlit/
│   └── app.py               # Chat UI with citations
├── tests/
│   ├── test_retrieve.py
│   ├── test_generate.py
│   └── test_guardrails.py
├── Dockerfile
├── modal_app.py             # Modal deployment
├── requirements.txt
└── pyproject.toml
```

## Evaluation Details

### Golden Set (eval/golden_set.json)
50 real questions from Proficio/CCIT stakeholders:
- 20 SQL generation ("write query for incident trend by team")
- 15 DAX measure requests ("create YoY growth measure")
- 10 Runbook lookup ("how to backfill ServiceNow data")
- 5 Refusal cases ("query not in docs")

### Metrics
```python
# RAGAS (retrieval + generation)
faithfulness, answer_relevancy, context_precision, context_recall

# Custom (domain-specific)
sql_execution_rate      # % generated SQL runs without error
sql_semantic_match      # % results match expected output
dax_syntax_valid        # % DAX measures parse correctly
citation_accuracy       # % citations point to correct doc
refusal_precision       # % correct "not in docs" refusals
```

### CI Gate (GitHub Actions)
```yaml
# Fails PR if:
- faithfulness < 0.90
- answer_relevancy < 0.85  
- sql_execution_rate < 0.80
```

## Deployment

### Modal (Recommended)
```bash
modal deploy modal_app.py
# Auto-scales, GPU fraction, secrets managed
```

### Docker
```bash
docker build -t rag-internal-docs .
docker run -p 8000:8000 -v $(pwd)/data:/app/data rag-internal-docs
```

## Guardrails

| Guardrail | Implementation |
|-----------|----------------|
| PII Detection | Presidio + regex (SSN, email, API keys) |
| Prompt Injection | Heuristic + LLM classifier |
| SQL Injection | Parameterized queries only, no raw execution |
| Refusal | "Not in docs" when context precision < 0.3 |
| Rate Limiting | 30 req/min per IP (Redis) |

## Adding Your Data

1. Drop files in `data/{category}/`
2. Run `python rag/index.py --data-dir data --collection internal_docs`
3. Eval: `python eval/run_eval.py`
4. Deploy

**Supported formats**: PDF, Markdown, SQL, TXT, CSV (for Q&A logs)

## License

MIT — Internal use only. Data not included.