# MLflow — step-by-step installation and configuration

> Wersja polska: [MLFLOW.PL.md](MLFLOW.PL.md)

MLflow is used in this project to compare RAG configurations, retain quality metrics and
evaluation artifacts, and—after data redaction is implemented—store LangGraph traces.

Official references: [self-hosting](https://mlflow.org/docs/latest/self-hosting/),
[architecture](https://mlflow.org/docs/latest/self-hosting/architecture/overview/),
[backend store](https://mlflow.org/docs/latest/self-hosting/architecture/backend-store/),
[official Docker image](https://mlflow.org/docs/latest/ml/docker), and
[LangGraph tracing](https://mlflow.org/docs/latest/genai/flavors/langchain/autologging/).

## 1. MVP architecture

For a single-host case study:

- Tracking Server and UI run in one container,
- metadata are stored in SQLite at `/mlflow/mlflow.db`,
- artifacts are stored under `/mlflow/artifacts`,
- `/mlflow` resides on the `mlflow-data` named volume,
- port `5000` is exposed only on `127.0.0.1`.

This is appropriate for one host and a small team. With multiple instances or higher
scale, move the backend to PostgreSQL and artifacts to object storage.

## 2. Start the Tracking Server

```bash
cd /opt/gmina-rag

docker compose --env-file observability/.env \
  -f docker-compose.observability.yml pull mlflow

docker compose --env-file observability/.env \
  -f docker-compose.observability.yml up -d mlflow

docker compose --env-file observability/.env \
  -f docker-compose.observability.yml logs --tail=100 mlflow
```

Check it from the server:

```bash
curl -fsS http://127.0.0.1:5000/health
```

If the installed MLflow version does not expose `/health`, check the main page response:

```bash
curl -I http://127.0.0.1:5000/
```

## 3. Access the UI

On the administrator workstation:

```bash
ssh -L 5000:127.0.0.1:5000 administrator@SERVER_ADDRESS
```

Open `http://127.0.0.1:5000`.

Do not expose MLflow directly to the Internet. If SSH access is insufficient, configure
a reverse proxy, TLS, authentication, and restrictive `--allowed-hosts` and CORS values
according to the security documentation for the installed version.

## 4. Install the client in the application environment

Observability dependencies are separated from the base environment:

```bash
cd /opt/gmina-rag
source .venv/bin/activate
pip install -e ".[observability]"
```

Check versions:

```bash
python -c "import mlflow, langgraph; print('mlflow', mlflow.__version__); print('langgraph', langgraph.__version__ if hasattr(langgraph, '__version__') else 'installed')"
```

Before enabling autologging, verify the LangChain compatibility range documented by the
installed MLflow version. Compatibility changes between releases and cannot be inferred
from a successful package installation alone.

## 5. Configure the client

The application runs outside the Compose network, but MLflow is published on host
localhost, so use:

```bash
export MLFLOW_TRACKING_URI=http://127.0.0.1:5000
export MLFLOW_EXPERIMENT_NAME=municipal-rag-assistant
```

In application or evaluation code:

```python
import mlflow

mlflow.set_tracking_uri("http://127.0.0.1:5000")
mlflow.set_experiment("municipal-rag-assistant")
```

## 6. Create the first test run

```python
import mlflow

mlflow.set_tracking_uri("http://127.0.0.1:5000")
mlflow.set_experiment("municipal-rag-assistant")

with mlflow.start_run(run_name="smoke-test"):
    mlflow.log_params({
        "llm_model": "not-selected",
        "embedding_model": "intfloat/multilingual-e5-base",
        "chunk_size": 900,
        "chunk_overlap": 150,
        "retrieval_top_k": 8,
        "dataset_version": "empty-index",
    })
    mlflow.log_metrics({
        "abstention_accuracy": 1.0,
        "evaluated_cases": 2,
    })
```

Run the script and verify that the experiment and run appear in the UI.

## 7. Evaluation logging

### Parameters

```text
llm_model
quantization
context_size
embedding_model
chunk_size
chunk_overlap
retrieval_top_k
reranker
prompt_version
dataset_version
git_commit
graph_mode
```

### Metrics

```text
recall_at_k
mrr
context_precision
context_recall
faithfulness
answer_relevance
citation_correctness
abstention_accuracy
mean_latency_ms
p95_latency_ms
error_rate
tokens_per_second
```

### Artifacts

- `eval/results/*.jsonl`,
- CSV/HTML reports,
- experiment configuration without secrets,
- prompt version,
- document manifest or checksum,
- comparison charts.

Example:

```python
from pathlib import Path
import mlflow

result = Path("eval/results/results.jsonl")

with mlflow.start_run(run_name="chunk-900-topk-8"):
    mlflow.log_params({"chunk_size": 900, "retrieval_top_k": 8})
    mlflow.log_metric("abstention_accuracy", 0.93)
    if result.exists():
        mlflow.log_artifact(result, artifact_path="evaluation")
```

## 8. LangGraph tracing

MLflow supports automatic LangGraph traces through:

```python
import mlflow

mlflow.set_tracking_uri("http://127.0.0.1:5000")
mlflow.set_experiment("municipal-rag-assistant")
mlflow.langchain.autolog(log_traces=True)
```

Call this before invoking the graph. LangGraph traces are logged automatically; do not
assume that the entire graph model is also logged automatically.

### Security gate

Do not enable tracing on real user traffic until the application has a tested data
redaction layer. A trace may contain:

- questions and answers,
- context passages,
- document names or identifiers,
- tool arguments,
- exception messages.

Minimum policy:

1. never log secrets or authentication data,
2. anonymize personal data,
3. prefer document identifiers over full text,
4. limit trace retention,
5. restrict MLflow access to project administrators.

Enable tracing on a synthetic golden set first, manually inspect each span type, and
only then consider broader use.

## 9. Run consistency

Every run should include:

- Git commit,
- dataset and prompt versions,
- complete RAG parameters,
- model and quantization versions,
- versions of key libraries,
- evaluation-report identifier.

Do not change parameters in the middle of a run. A new configuration means a new run.
Repeated executions may share a grouping tag.

## 10. Backup and restore

SQLite and artifacts must be copied as one consistent unit. A simple procedure for this
case study:

```bash
docker compose --env-file observability/.env \
  -f docker-compose.observability.yml stop mlflow

docker run --rm \
  -v rag_on_premise_mlflow-data:/source:ro \
  -v "$PWD/backups:/backup" \
  alpine tar -czf /backup/mlflow-$(date +%F).tar.gz -C /source .

docker compose --env-file observability/.env \
  -f docker-compose.observability.yml start mlflow
```

The volume name depends on the Compose project name; inspect it with
`docker volume ls`. A backup is considered valid only after a restore test into a new
volume.

## 11. Migrate to PostgreSQL when needed

Consider PostgreSQL when:

- more processes or people use MLflow,
- the number of runs and traces grows quickly,
- stronger backup and access-control mechanisms are required,
- MLflow becomes a longer-lived team service.

Changing the backend is not itself a data migration. Prepare a separate migration plan,
backup, restore test, and maintenance window.
