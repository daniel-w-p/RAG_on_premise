# MLflow — instalacja i konfiguracja krok po kroku

> English version: [MLFLOW.EN.md](MLFLOW.EN.md)

MLflow służy w tym projekcie do porównywania konfiguracji RAG, przechowywania metryk
jakości, artefaktów ewaluacji i — po wdrożeniu redakcji danych — trace'ów LangGraph.

Oficjalne materiały: [self-hosting](https://mlflow.org/docs/latest/self-hosting/),
[architektura](https://mlflow.org/docs/latest/self-hosting/architecture/overview/),
[backend store](https://mlflow.org/docs/latest/self-hosting/architecture/backend-store/),
[oficjalny obraz Docker](https://mlflow.org/docs/latest/ml/docker) oraz
[LangGraph tracing](https://mlflow.org/docs/latest/genai/flavors/langchain/autologging/).

## 1. Architektura MVP

Dla case study na jednym serwerze:

- Tracking Server i UI działają w jednym kontenerze,
- metadata są zapisywane w SQLite `/mlflow/mlflow.db`,
- artefakty są zapisywane w `/mlflow/artifacts`,
- katalog `/mlflow` znajduje się w nazwanym wolumenie `mlflow-data`,
- port `5000` jest dostępny wyłącznie na `127.0.0.1`.

To rozwiązanie jest właściwe dla jednego hosta i małego zespołu. Przy wielu instancjach
lub większej skali backend należy przenieść do PostgreSQL, a artefakty do magazynu
obiektowego.

## 2. Uruchomienie Tracking Server

```bash
cd /opt/gmina-rag

docker compose --env-file observability/.env \
  -f docker-compose.observability.yml pull mlflow

docker compose --env-file observability/.env \
  -f docker-compose.observability.yml up -d mlflow

docker compose --env-file observability/.env \
  -f docker-compose.observability.yml logs --tail=100 mlflow
```

Sprawdź z serwera:

```bash
curl -fsS http://127.0.0.1:5000/health
```

Jeżeli używana wersja MLflow nie udostępnia `/health`, sprawdź kod odpowiedzi strony
głównej:

```bash
curl -I http://127.0.0.1:5000/
```

## 3. Dostęp do UI

Na komputerze administratora:

```bash
ssh -L 5000:127.0.0.1:5000 administrator@ADRES_SERWERA
```

Otwórz `http://127.0.0.1:5000`.

MLflow nie powinien być wystawiany bezpośrednio do Internetu. Jeśli dostęp przez SSH
nie wystarcza, skonfiguruj reverse proxy, TLS, uwierzytelnienie i restrykcyjne wartości
`--allowed-hosts` oraz CORS zgodnie z dokumentacją bezpieczeństwa używanej wersji.

## 4. Instalacja klienta w aplikacji

Zależności obserwowalności są oddzielone od bazowego środowiska:

```bash
cd /opt/gmina-rag
source .venv/bin/activate
pip install -e ".[observability]"
```

Sprawdź wersje:

```bash
python -c "import mlflow, langgraph; print('mlflow', mlflow.__version__); print('langgraph', langgraph.__version__ if hasattr(langgraph, '__version__') else 'installed')"
```

Przed włączeniem autologgingu sprawdź w dokumentacji MLflow zakres wersji LangChain,
dla których integracja została zweryfikowana. Kompatybilność zmienia się pomiędzy
wydaniami; nie należy jej zakładać wyłącznie na podstawie udanej instalacji.

## 5. Konfiguracja klienta

Na serwerze aplikacja działa poza siecią Compose, ale port MLflow jest opublikowany na
localhost, dlatego używa:

```bash
export MLFLOW_TRACKING_URI=http://127.0.0.1:5000
export MLFLOW_EXPERIMENT_NAME=municipal-rag-assistant
```

W kodzie lub skrypcie ewaluacji:

```python
import mlflow

mlflow.set_tracking_uri("http://127.0.0.1:5000")
mlflow.set_experiment("municipal-rag-assistant")
```

## 6. Pierwszy run testowy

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

Uruchom skrypt i sprawdź w UI, czy pojawił się eksperyment oraz run.

## 7. Co logować podczas ewaluacji

### Parametry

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

### Metryki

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

### Artefakty

- wyniki `eval/results/*.jsonl`,
- raport CSV/HTML,
- konfiguracja eksperymentu bez sekretów,
- wersja promptu,
- manifest dokumentów lub jego suma kontrolna,
- wykresy porównawcze.

Przykład:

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

## 8. Tracing LangGraph

MLflow obsługuje automatyczne trace'y LangGraph przez:

```python
import mlflow

mlflow.set_tracking_uri("http://127.0.0.1:5000")
mlflow.set_experiment("municipal-rag-assistant")
mlflow.langchain.autolog(log_traces=True)
```

Wywołanie należy wykonać przed użyciem grafu. Dla LangGraph automatycznie logowane są
trace'y; nie należy zakładać automatycznego zapisu całego modelu.

### Warunek bezpieczeństwa

Nie włączaj tracingu na ruchu użytkowników, dopóki aplikacja nie posiada testowanej
redakcji danych. Trace może zawierać:

- pytanie i odpowiedź,
- fragmenty kontekstu,
- nazwy lub identyfikatory dokumentów,
- argumenty narzędzi,
- komunikaty wyjątków.

Minimalna polityka:

1. nie logować sekretów ani danych uwierzytelniających,
2. anonimizować dane osobowe,
3. preferować identyfikatory dokumentów zamiast pełnego tekstu,
4. ograniczyć retencję trace'ów,
5. zapewnić dostęp do MLflow wyłącznie administratorom projektu.

Najpierw włącz tracing dla syntetycznego golden setu, następnie przejrzyj ręcznie każdy
typ spanów i dopiero podejmij decyzję o szerszym użyciu.

## 9. Spójność runów

Każdy run powinien zawierać:

- commit Git,
- wersję datasetu i promptu,
- komplet parametrów RAG,
- wersję modelu i kwantyzacji,
- wersje kluczowych bibliotek,
- identyfikator raportu ewaluacyjnego.

Nie zmieniaj parametrów w połowie runu. Nowa konfiguracja oznacza nowy run. Powtórzenia
tej samej konfiguracji mogą mieć wspólny tag grupujący.

## 10. Backup i odtworzenie

SQLite i artefakty muszą być kopiowane jako spójna całość. Najprostsza procedura dla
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

Nazwa wolumenu zależy od nazwy projektu Compose; sprawdź ją przez `docker volume ls`.
Kopia jest poprawna dopiero po wykonaniu testu odtworzenia do nowego wolumenu.

## 11. Migracja do PostgreSQL

Rozważ PostgreSQL, gdy:

- z MLflow korzysta więcej procesów lub osób,
- liczba runów i trace'ów szybko rośnie,
- potrzebne są lepsze mechanizmy backupu i kontroli dostępu,
- MLflow ma działać jako trwalsza usługa zespołowa.

Zmiana backendu nie zastępuje migracji danych. Przed przejściem przygotuj osobny plan,
backup, test odtworzenia i okno serwisowe.
