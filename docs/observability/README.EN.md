# Observability — documentation index

> Wersja polska: [README.PL.md](README.PL.md)

The observability layer is an optional extension of the base application stack. It is
started with the separate `docker-compose.observability.yml` file.

## Documents

1. [`PLAN.EN.md`](PLAN.EN.md) — scope, architecture, metrics, cardinality, and privacy.
2. [`PROMETHEUS.EN.md`](PROMETHEUS.EN.md) — Prometheus, node_exporter, and GPU exporter installation.
3. [`GRAFANA.EN.md`](GRAFANA.EN.md) — installation, provisioning, and dashboard creation.
4. [`MLFLOW.EN.md`](MLFLOW.EN.md) — Tracking Server, experiments, artifacts, and LangGraph tracing.
5. [`../../ROADMAP.md`](../../ROADMAP.md) — implementation order and acceptance criteria in Polish.

## Ports

| Service | Port | Default exposure |
|---|---:|---|
| Prometheus | 9090 | Server `127.0.0.1` |
| Grafana | 3000 | Server `127.0.0.1` |
| MLflow | 5000 | Server `127.0.0.1` |
| node_exporter | 9100 | Host/LAN, restricted by firewall |
| DCGM Exporter | 9400 | Compose network only |
| FastAPI | 8080 | Kiosk network |

Connect to the administrative interfaces through an SSH tunnel:

```bash
ssh -L 3000:127.0.0.1:3000 \
    -L 9090:127.0.0.1:9090 \
    -L 5000:127.0.0.1:5000 administrator@SERVER_ADDRESS
```

After establishing the tunnel, the interfaces are available locally at
`http://127.0.0.1:3000`, `http://127.0.0.1:9090`, and `http://127.0.0.1:5000`.

