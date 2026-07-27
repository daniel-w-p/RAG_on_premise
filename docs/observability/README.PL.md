# Obserwowalność — indeks dokumentacji

> English version: [README.EN.md](README.EN.md)

Warstwa obserwowalności jest dodatkiem do bazowego stosu aplikacji. Uruchamia się ją
osobnym plikiem `docker-compose.observability.yml`.

## Dokumenty

1. [`PLAN.PL.md`](PLAN.PL.md) — zakres, architektura, metryki, kardynalność i prywatność.
2. [`PROMETHEUS.PL.md`](PROMETHEUS.PL.md) — instalacja Prometheusa, node_exporter i exportera GPU.
3. [`GRAFANA.PL.md`](GRAFANA.PL.md) — instalacja, provisioning i tworzenie dashboardów.
4. [`MLFLOW.PL.md`](MLFLOW.PL.md) — Tracking Server, eksperymenty, artefakty i tracing LangGraph.
5. [`../../ROADMAP.md`](../../ROADMAP.md) — kolejność realizacji i kryteria odbioru.

## Porty

| Usługa | Port | Domyślna ekspozycja |
|---|---:|---|
| Prometheus | 9090 | `127.0.0.1` serwera |
| Grafana | 3000 | `127.0.0.1` serwera |
| MLflow | 5000 | `127.0.0.1` serwera |
| node_exporter | 9100 | host/LAN ograniczony firewallem |
| DCGM Exporter | 9400 | tylko sieć Compose |
| FastAPI | 8080 | sieć kiosków |

Do paneli administracyjnych łącz się tunelem SSH, na przykład:

```bash
ssh -L 3000:127.0.0.1:3000 \
    -L 9090:127.0.0.1:9090 \
    -L 5000:127.0.0.1:5000 administrator@ADRES_SERWERA
```

Po zestawieniu tunelu interfejsy są dostępne lokalnie pod adresami odpowiednio
`http://127.0.0.1:3000`, `http://127.0.0.1:9090` i `http://127.0.0.1:5000`.
