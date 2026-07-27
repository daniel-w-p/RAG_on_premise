# Municipality RAG Case Study

> **Polish version:** [README.PL.md](README.PL.md)

**A local, auditable RAG assistant for municipal documents, with thin Raspberry Pi clients and a central GPU server.**

This project is a **case study / proof of concept**, not a production-ready deployment. Its purpose is to design, run, and evaluate a local RAG system that answers questions about municipal documents using a vector database, LangGraph, and a local LLM such as Gemma 4.

The proposed architecture consists of:

- **Raspberry Pi** devices acting as thin kiosk-mode UI clients,
- a **local GPU server** equipped with an RTX 4000 Ada 20 GB or better,
- **Qdrant** as the vector database,
- **LangGraph** as the RAG workflow orchestrator,
- a **local LLM** served through `llama.cpp` or `vLLM`,
- **answer-quality metrics** covering retrieval relevance, grounding, citation correctness, and abstention behavior.

---

## 1. Project goal

The goal is to build a demonstrator of a local municipal knowledge assistant that:

1. indexes public documents such as PDF, DOCX, and HTML files, resolutions, executive orders, regulations, forms, and announcements,
2. accepts natural-language questions,
3. retrieves relevant document passages from a vector database,
4. generates an answer using a local LLM,
5. displays the sources used to produce the answer,
6. can abstain when the indexed documents provide insufficient evidence,
7. records the data required to evaluate RAG quality.

The project is not intended to replace a municipal office, public administration staff, or an official interpretation of local law. It demonstrates a local AI/RAG architecture and methods for evaluating answer quality.

---

## 2. Case-study scope

- a local knowledge base built from municipal documents,
- PDF/DOCX/HTML document ingestion,
- document chunking and embedding,
- storage of embeddings in Qdrant,
- user questions submitted through a simple web interface,
- LangGraph as the RAG decision graph,
- a local LLM,
- a Raspberry Pi kiosk client,
- support for 1–3 Raspberry Pi devices,
- result and metric logging,
- comparison of model variants and retrieval parameters.

---

## 3. Core idea

Instead of a conventional chatbot, the project implements **controlled RAG**:

1. the user asks a question,
2. the system rewrites it as a search query,
3. the retriever obtains the most relevant document passages,
4. the system evaluates whether the context is sufficient,
5. the model generates an answer based only on the retrieved passages,
6. the answer is checked for citations and unsupported claims,
7. the result is stored for later evaluation.

An essential capability is the following response:

> I could not find sufficient evidence in the indexed documents to provide a reliable answer.

In public administration—and elsewhere—this is preferable to producing a plausible but unsupported answer.

---

## 4. Example questions

- How can I report a missed waste collection?
- What is the municipal waste management fee?
- When is bulky waste collected?
- How can I rent a village community hall?
- Which resolution defines property-tax rates?
- Where can I find the waste declaration form?
- May I cut down a tree on private property?
- Which documents are required with the application?
- Provide the legal basis for this answer.
- Is there a waste collection schedule for 2028?

The final question is important because it tests whether the system abstains when a document does not exist or has not been indexed.

---

## 5. Logical architecture

```mermaid
flowchart TD
    A[Municipal documents: PDF, DOCX, HTML] --> B[Ingestion]
    B --> C[Text extraction and cleaning]
    C --> D[Chunking]
    D --> E[Embedding]
    E --> F[Qdrant]

    U[User on Raspberry Pi] --> G[FastAPI]
    G --> H[LangGraph]
    H --> I[Query rewriting]
    I --> J[Retriever]
    J --> F
    F --> K[Reranking / context selection]
    K --> L{Is the context sufficient?}
    L -- No --> M[Abstain]
    L -- Yes --> N[LLM]
    N --> O[Citation verification]
    O --> P[Answer]
    P --> Q[Logs and metrics]
```

---

## 6. Hardware architecture

```text
             LAN / Ethernet

┌───────────────┐
│ Raspberry Pi 1│──┐
│ Chromium kiosk│  │
└───────────────┘  │
                   │
┌───────────────┐  │      ┌────────────────────────────┐
│ Raspberry Pi 2│──┼────▶│ Linux GPU server + Ada GPU │
│ Chromium kiosk│  │      │                            │
└───────────────┘  │      │ FastAPI                    │
                   │      │ LangGraph                  │
┌───────────────┐  │      │ Qdrant                     │
│ Raspberry Pi 3│──┘      │ llama.cpp / vLLM           │
│ Chromium kiosk│         │ SQLite / PostgreSQL logs   │
└───────────────┘         └────────────────────────────┘
```

### GPU server

Minimum practical configuration:

- Linux, for example Ubuntu 22.04/24.04,
- RTX 4000 Ada 20 GB-class GPU,
- 64 GB RAM,
- NVMe storage,
- Docker,
- Python 3.10+.

More comfortable configuration:

- RTX 5000 Ada 32 GB or better,
- 128 GB RAM,
- additional capacity for longer contexts, larger models, and concurrent requests.

### Raspberry Pi

- Raspberry Pi 5 with preferably 4 GB or 8 GB RAM,
- 64-bit Raspberry Pi OS with desktop,
- Chromium in kiosk mode,
- Ethernet rather than Wi-Fi,
- optional touchscreen, microphone, and speakers.

---

## 7. Main software components

| Component | Role |
|---|---|
| FastAPI | API for Raspberry Pi clients and the web frontend |
| LangGraph | Graph controlling the RAG workflow |
| Qdrant | Document vector database |
| llama.cpp | Lightweight inference backend for GGUF models |
| vLLM | Alternative inference backend for a more powerful server |
| Sentence Transformers / EmbeddingGemma | Document and query embeddings |
| PyMuPDF / python-docx / BeautifulSoup | Document text extraction |
| SQLite / PostgreSQL | Experiment and answer logs |
| Chromium kiosk | Raspberry Pi user interface |

---

## 8. Proposed LangGraph nodes

| Node | Description |
|---|---|
| `classify_intent` | Recognizes question types such as procedure, fee, resolution, form, schedule, or out-of-scope request. |
| `rewrite_query` | Rewrites the user's question as a search query. |
| `metadata_filter` | Selects filters based on year, document type, category, or organizational unit. |
| `retrieve_vector` | Retrieves vector-search candidates from Qdrant. |
| `retrieve_keyword` | Optionally searches for terms, resolution numbers, and dates. |
| `merge_rerank` | Merges results and selects the best passages. |
| `context_check` | Checks whether the retrieved context is sufficient. |
| `answer_generator` | Generates an answer using the local LLM. |
| `citation_verifier` | Checks that the answer cites sources and contains no unsupported claims. |
| `evaluation_logger` | Records data required for evaluation. |

---

## 9. Quality metrics

### Retrieval metrics

| Metric | Meaning |
|---|---|
| Recall@k | Whether the correct document or passage appears in the top-k results. |
| MRR | The rank of the first relevant result. |
| nDCG@k | Whether more relevant documents are ranked higher. |
| Context precision | Whether the retrieved context is relevant. |
| Context recall | Whether the context contains the information required to answer. |

### Generation metrics

| Metric | Meaning |
|---|---|
| Faithfulness / groundedness | Whether the answer follows from the context. |
| Answer relevance | Whether the answer addresses the question. |
| Citation accuracy | Whether cited sources support the answer's claims. |
| Factual correctness | Whether the answer matches the prepared reference answer. |
| Abstention accuracy | Whether the system abstains when it should. |
| Completeness | Whether the answer contains all required elements. |

### System metrics

| Metric | Meaning |
|---|---|
| End-to-end latency | Total response time. |
| Time to first token | Time until generation begins. |
| Tokens/s | Model generation speed. |
| VRAM usage | GPU memory consumption. |
| Queue time | Waiting time with three clients. |
| Energy per answer | Energy cost of producing an answer. |

---

## 10. Test data

Recommended evaluation set:

- 100 straightforward questions,
- 50 questions requiring multiple passages,
- 30 questions dependent on a date or document version,
- 30 questions that should trigger abstention,
- 20 adversarial questions containing outdated or incorrect assumptions.

Example record:

```json
{
  "question": "What is the municipal waste fee in 2026?",
  "expected_answer": "The rate is ...",
  "gold_doc_id": "waste_resolution_2026",
  "gold_passages": ["section_2", "section_3"],
  "required_fields": ["rate", "period", "legal_basis"],
  "should_abstain": false
}
```

Negative example:

```json
{
  "question": "What will the waste collection schedule be in 2028?",
  "expected_answer": "There is insufficient evidence in the currently indexed documents.",
  "gold_doc_id": null,
  "should_abstain": true
}
```

---

## 11. Case-study limitations

- Municipal documents may be inconsistent, poorly scanned, or outdated.
- PDFs containing tables or scanned pages may require a separate OCR pipeline.
- A local model may provide lower quality than large cloud-hosted models.
- The RTX 4000 Ada 20 GB configuration requires careful context-length management.
- The system should not generate answers without sources.
- The project does not cover legal liability or production-grade security.

---

## 12. Main project hypothesis

> A graph-controlled RAG workflow using LangGraph, context validation, and enforced abstention reduces hallucinations and unsupported claims in a local RAG system.

The project should test this hypothesis by comparing:

1. a simple `retrieve → generate` pipeline,
2. a LangGraph pipeline with `context_check`, `citation_verifier`, and `abstain`.

---

## 13. Minimum demo

The minimum demo should show:

1. a page running on a Raspberry Pi,
2. a user question,
3. retrieval of document passages,
4. an answer generated by the local model,
5. answer sources,
6. confidence information,
7. recorded metrics,
8. an example of abstention.

---

## 14. Current implementation status

The repository contains a runnable MVP skeleton: FastAPI and a kiosk UI, controlled
abstention with an empty index, PDF/DOCX/HTML/TXT ingestion, embeddings and Qdrant,
an OpenAI-compatible local LLM backend, SQLite logging, CSV/JSONL export, and evaluation.

Not having selected a municipality yet is a supported state. With no documents,
the `/api/ask` endpoint does not attempt to provide a factual answer. Documents can
later be added to `data/raw/` and indexed without changing the code.

### Quick start

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env      # Windows: Copy-Item .env.example .env
docker compose up -d
python -m app.ingestion
uvicorn app.main:app --reload --port 8080
```

Then open `http://127.0.0.1:8080`. Run the tests with `pytest`.

### Adding real data

1. Select a municipality and verify the applicable rules for reusing its public documents.
2. Place only public documents containing no personal data in `data/raw/`.
3. Complete the metadata and `eval/golden_set.jsonl` using the real sources.
4. Run ingestion, manually inspect a sample of the chunks, and only then run evaluation.

### Target Linux server with RTX 4000 Ada 20 GB

Development on Windows remains possible, but the target environment is a separate Linux
server. Qdrant and `llama-server` listen only on `127.0.0.1`, while FastAPI listens on
`0.0.0.0:8080`. Raspberry Pi kiosks therefore have no direct access to the database or
model. Installation instructions, systemd services, and GPU parameters are documented in
[`deploy/README-LINUX.md`](deploy/README-LINUX.md).

---

## 15. License

The source code in this project is released under the MIT License. See [`LICENSE`](LICENSE)
for the complete license text.

Third-party libraries, tools, container images, language models, and embedding models are
not covered by this repository's MIT License. Each component remains subject to the terms
specified by its author or provider. Before deployment, publication of the demonstrator,
or commercial use, verify in particular the licenses of the selected LLM and embedding
model, as well as the terms governing reuse of municipal documents.

---

## 16. Observability and MLOps

The Prometheus, Grafana, and MLflow deployment plan is documented in
[`docs/observability/README.EN.md`](docs/observability/README.EN.md). The extended implementation order
and acceptance criteria are available in [`ROADMAP.md`](ROADMAP.md) (Polish).
