# Plan warstwy monitoringu i MLOps

> English version: [PLAN.EN.md](PLAN.EN.md)

## Cel

Warstwa monitoringu ma odpowiadać na trzy różne grupy pytań:

| Narzędzie | Pytanie | Rodzaj danych |
|---|---|---|
| Prometheus | Co dzieje się z systemem teraz i w czasie? | Lekkie metryki liczbowe |
| Grafana | Jak stan systemu zmienia się i gdzie występuje problem? | Dashboardy i alerty oparte na metrykach |
| MLflow | Dlaczego jedna konfiguracja RAG działa lepiej od innej? | Runy, parametry, metryki jakości, artefakty i trace'y |

Prometheus nie zastępuje MLflow, a MLflow nie powinien być używany jako system
monitoringu infrastruktury. Identyfikator konkretnego żądania może łączyć log aplikacji
z trace'em, ale nie może być etykietą Prometheusa.

## Docelowa architektura

```mermaid
flowchart LR
    R1["RPi-01 node_exporter"] --> P["Prometheus"]
    R2["RPi-02 node_exporter"] --> P
    R3["RPi-03 node_exporter"] --> P
    N["Linux node_exporter"] --> P
    G["DCGM lub nvidia-smi exporter"] --> P
    A["FastAPI /metrics"] --> P
    P --> D["Grafana"]
    A --> M["MLflow Tracking + Tracing"]
    E["Ewaluacja RAG"] --> M
```

Centralne usługi działają na serwerze Linux. Porty `9090`, `3000` i `5000` są domyślnie
przypięte do `127.0.0.1`; administracja odbywa się tunelem SSH. Prometheus łączy się
przez LAN z exporterami Raspberry Pi. API kiosku pozostaje jedyną usługą aplikacyjną
dostępną dla terminali.

## Zakres metryk

### Infrastruktura

- CPU, load average, RAM i swap,
- zajętość i I/O dysku,
- ruch i błędy sieciowe,
- uptime oraz liczba procesów,
- temperatura Raspberry Pi przez textfile collector lub osobny lekki exporter.

### GPU

- wykorzystanie GPU i kontrolera pamięci,
- zajęta VRAM,
- temperatura,
- pobór mocy,
- ewentualnie zegary i throttling.

DCGM Exporter jest preferowany dopiero po potwierdzeniu wsparcia konkretnej karty,
sterownika i wersji DCGM. W przeciwnym razie zakres MVP wykorzysta exporter oparty na
`nvidia-smi`. Nie wolno utrzymywać dwóch exporterów publikujących te same metryki.

### API i LangGraph

Planowane nazwy metryk:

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

Histogramy muszą mieć buckety dobrane po pierwszym teście obciążeniowym. Nazwy modeli
i węzłów mogą być etykietami, jeśli pochodzą z małego, kontrolowanego zbioru wartości.

## Zasady kardynalności

Do etykiet Prometheusa nie trafiają:

- treść pytania lub odpowiedzi,
- `run_id`, `trace_id` ani identyfikator użytkownika,
- ścieżka lub nazwa każdego dokumentu,
- pełny komunikat wyjątku,
- dowolne wartości generowane swobodnie przez użytkownika.

Dopuszczalne etykiety mają małe zbiory wartości, na przykład `node`, `status`,
`endpoint`, `model_family`, `device` i `error_type`. Każda nowa etykieta wymaga
oszacowania liczby możliwych kombinacji.

## MLflow: parametry, metryki i artefakty

Parametry runu:

- `llm_model`, `quantization`, `context_size`,
- `embedding_model`, `chunk_size`, `chunk_overlap`,
- `retrieval_top_k`, `reranker`, `prompt_version`,
- `dataset_version`, commit Git i tryb grafu.

Metryki:

- Recall@k, MRR, context precision/recall,
- faithfulness, answer relevance i citation correctness,
- abstention accuracy,
- średnia i P95 latencji, error rate i tokens/s.

Artefakty:

- snapshot konfiguracji bez sekretów,
- użyty golden set lub jego wersja i suma kontrolna,
- odpowiedzi ewaluacyjne JSONL,
- raporty CSV/HTML i wykresy,
- wersja promptu i manifest dokumentów bez ich poufnej treści.

## Prywatność trace'ów

MLflow Tracing może przechwytywać pytania, odpowiedzi, kontekst i argumenty narzędzi.
Domyślna polityka dla demonstratora powinna być restrykcyjna:

1. tracing treści jest wyłączony, dopóki nie powstanie redaktor danych,
2. dane osobowe i sekrety są usuwane przed wysłaniem,
3. preferowane są identyfikatory dokumentów zamiast pełnych fragmentów,
4. dostęp do MLflow nie jest publiczny,
5. retencja trace'ów jest jawna i krótsza niż retencja zagregowanych metryk.

## Dashboardy

1. `System overview`: dostępność API, kiosków, Qdrant, LLM i exporterów.
2. `Linux server`: CPU, pamięć, dyski, sieć, uptime.
3. `Raspberry Pi`: `up`, temperatura, CPU, pamięć, połączenie i latencja.
4. `GPU/LLM`: GPU, VRAM, temperatura, moc, throughput i czas LLM.
5. `LangGraph`: liczba wywołań, czas i błędy według węzła.
6. `RAG`: retrieval P50/P95, liczba chunków, puste wyniki, score i cytowania.

## SLI i początkowe progi demonstratora

Progi są hipotezami do kalibracji, nie gwarancjami SLA:

- dostępność API podczas testu ≥ 99%,
- odsetek błędów API < 2%,
- P95 odpowiedzi < 10 s dla wybranego modelu,
- każdy kiosk widoczny jako `up=1`,
- wolne miejsce na partycji danych > 15%,
- temperatura GPU poniżej limitu ustalonego na podstawie specyfikacji urządzenia,
- brak utrzymującego się OOM lub restartów `llama-server`.

## Retencja i backup

- Prometheus: startowo 30 dni i jawny limit rozmiaru TSDB,
- Grafana: provisioning w Git; wolumen zawiera tylko stan pomocniczy,
- MLflow: backup SQLite i katalogu artefaktów jako spójnej pary,
- trace'y: okres retencji ustalony po analizie prywatności,
- dashboardy i reguły alertów: wersjonowane w repozytorium.

## Kolejność realizacji

1. node_exporter na serwerze i Raspberry Pi,
2. Prometheus oraz dashboard infrastruktury,
3. zweryfikowany exporter GPU,
4. metryki FastAPI, LangGraph, RAG i LLM,
5. dashboardy aplikacyjne,
6. MLflow Tracking dla eksperymentów offline,
7. redakcja danych i dopiero potem tracing LangGraph,
8. ewaluacja porównawcza i test obciążeniowy.

Szczegółowe zadania i kryteria odbioru znajdują się w [`ROADMAP.md`](../../ROADMAP.md).
