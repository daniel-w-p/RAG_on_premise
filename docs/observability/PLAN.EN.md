# Observability and MLOps layer plan

> Wersja polska: [PLAN.PL.md](PLAN.PL.md)

## Goal

The observability layer should answer three different groups of questions:

| Tool | Question | Data type |
|---|---|---|
| Prometheus | What is happening to the system now and over time? | Lightweight numeric metrics |
| Grafana | How does the system state change, and where is the problem? | Metric-based dashboards and alerts |
| MLflow | Why does one RAG configuration perform better than another? | Runs, parameters, quality metrics, artifacts, and traces |

Prometheus does not replace MLflow, and MLflow should not be used as infrastructure
monitoring. A request identifier may connect an application log to a trace, but it must
not become a Prometheus label.

## Target architecture

```mermaid
flowchart LR
    R1["RPi-01 node_exporter"] --> P["Prometheus"]
    R2["RPi-02 node_exporter"] --> P
    R3["RPi-03 node_exporter"] --> P
    N["Linux node_exporter"] --> P
    G["DCGM or nvidia-smi exporter"] --> P
    A["FastAPI /metrics"] --> P
    P --> D["Grafana"]
    A --> M["MLflow Tracking + Tracing"]
    E["RAG evaluation"] --> M
```

The central services run on the Linux server. Ports `9090`, `3000`, and `5000` bind to
`127.0.0.1` by default, and administration uses an SSH tunnel. Prometheus reaches the
Raspberry Pi exporters through the LAN. The kiosk API remains the only application
service exposed to the terminals.

## Metric scope

### Infrastructure

- CPU, load average, RAM, and swap,
- disk usage and I/O,
- network traffic and errors,
- uptime and process count,
- Raspberry Pi temperature via the textfile collector or a small dedicated exporter.

### GPU

- GPU and memory-controller utilization,
- used VRAM,
- temperature,
- power draw,
- optionally clocks and throttling.

DCGM Exporter is preferred only after verifying support for the exact GPU, driver, and
DCGM version. Otherwise, the MVP uses an exporter based on `nvidia-smi`. Two exporters
must not publish duplicate metrics simultaneously.

### API and LangGraph

Planned metric names:

```text
assistant_requests_total{endpoint,status}
assistant_errors_total{component,error_type}
assistant_active_requests
assistant_request_duration_seconds{endpoint}
assistant_abstentions_total{reason}

langgraph_node_duration_seconds{node,status}
langgraph_node_errors_total{node,error_type}

rag_retrieval_duration_seconds{status}
rag_documents_retrieved
rag_empty_results_total
rag_best_score
rag_answer_with_citations_total{status}

llm_request_duration_seconds{model,status}
llm_generated_tokens_total{model}
llm_tokens_per_second{model}
```

Histogram buckets must be tuned after the first load test. Model and node names may be
labels when they come from a small, controlled set.

## Cardinality rules

Prometheus labels must not contain:

- question or answer text,
- `run_id`, `trace_id`, or user identifiers,
- per-document paths or names,
- full exception messages,
- arbitrary values supplied by users.

Allowed labels have small value sets, such as `node`, `status`, `endpoint`,
`model_family`, `device`, and `error_type`. Every new label requires an estimate of the
number of possible combinations.

## MLflow: parameters, metrics, and artifacts

Run parameters:

- `llm_model`, `quantization`, `context_size`,
- `embedding_model`, `chunk_size`, `chunk_overlap`,
- `retrieval_top_k`, `reranker`, `prompt_version`,
- `dataset_version`, Git commit, and graph mode.

Metrics:

- Recall@k, MRR, context precision/recall,
- faithfulness, answer relevance, and citation correctness,
- abstention accuracy,
- mean and P95 latency, error rate, and tokens/s.

Artifacts:

- configuration snapshot without secrets,
- golden-set version and checksum,
- JSONL evaluation answers,
- CSV/HTML reports and charts,
- prompt version and a document manifest without confidential content.

## Trace privacy

MLflow Tracing can capture questions, answers, context, and tool arguments. The default
policy for this demonstrator should be restrictive:

1. content tracing remains disabled until a data redactor exists,
2. personal data and secrets are removed before transmission,
3. document identifiers are preferred over complete passages,
4. MLflow is not publicly exposed,
5. trace retention is explicit and shorter than aggregated metric retention.

## Dashboards

1. `System overview`: availability of API, kiosks, Qdrant, LLM, and exporters.
2. `Linux server`: CPU, memory, disks, network, and uptime.
3. `Raspberry Pi`: `up`, temperature, CPU, memory, connection, and latency.
4. `GPU/LLM`: GPU, VRAM, temperature, power, throughput, and LLM duration.
5. `LangGraph`: calls, duration, and errors by node.
6. `RAG`: retrieval P50/P95, chunk count, empty results, scores, and citations.

## Initial demonstrator SLIs

These thresholds are hypotheses to calibrate, not SLA guarantees:

- API availability during a test ≥ 99%,
- API error ratio < 2%,
- answer P95 < 10 s for the selected model,
- every kiosk visible as `up=1`,
- free space on the data partition > 15%,
- GPU temperature below the limit derived from the exact device specification,
- no sustained OOM conditions or `llama-server` restart loops.

## Retention and backup

- Prometheus: initially 30 days with an explicit TSDB size limit,
- Grafana: provisioning in Git; the volume stores supplementary state,
- MLflow: back up SQLite and artifacts as one consistent pair,
- traces: retention chosen after privacy review,
- dashboards and alert rules: versioned in the repository.

## Implementation order

1. node_exporter on the server and Raspberry Pi devices,
2. Prometheus and an infrastructure dashboard,
3. a verified GPU exporter,
4. FastAPI, LangGraph, RAG, and LLM metrics,
5. application dashboards,
6. MLflow Tracking for offline experiments,
7. data redaction followed by LangGraph tracing,
8. comparative evaluation and load testing.

Detailed tasks and acceptance criteria are in [`ROADMAP.md`](../../ROADMAP.md).
