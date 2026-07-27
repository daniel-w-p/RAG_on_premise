# Grafana — step-by-step installation and configuration

> Wersja polska: [GRAFANA.PL.md](GRAFANA.PL.md)

Grafana runs in a container and uses a provisioned Prometheus data source. Prometheus is
a built-in data source and requires no additional plugin. Official references:
[Grafana in Docker](https://grafana.com/docs/grafana/latest/setup-grafana/installation/docker/),
[provisioning](https://grafana.com/docs/grafana/latest/administration/provisioning/), and
the [Prometheus data source](https://grafana.com/docs/grafana/latest/datasources/prometheus/).

## 1. Set the administrator password

If this was not done while installing Prometheus:

```bash
cd /opt/gmina-rag
cp observability/.env.example observability/.env
chmod 600 observability/.env
```

Generate a password:

```bash
openssl rand -base64 32
```

Enter it as `GRAFANA_ADMIN_PASSWORD` in `observability/.env`. Do not commit the `.env`
file and do not retain the `CHANGE_ME` value.

## 2. Review provisioning

The repository contains:

```text
observability/grafana/provisioning/datasources/prometheus.yml
observability/grafana/provisioning/dashboards/default.yml
observability/grafana/dashboards/
```

The data source uses `http://prometheus:9090` because both containers run in the same
Compose network. Do not replace this address with `localhost:9090`: inside the Grafana
container, `localhost` means Grafana itself, not Prometheus.

## 3. Start Grafana

```bash
docker compose --env-file observability/.env \
  -f docker-compose.observability.yml \
  up -d prometheus grafana

docker compose --env-file observability/.env \
  -f docker-compose.observability.yml ps

docker compose --env-file observability/.env \
  -f docker-compose.observability.yml logs --tail=100 grafana
```

Grafana is available only on server address `127.0.0.1:3000`.

## 4. Connect over SSH

On the administrator workstation:

```bash
ssh -L 3000:127.0.0.1:3000 administrator@SERVER_ADDRESS
```

Open `http://127.0.0.1:3000` and sign in with `GRAFANA_ADMIN_USER` and
`GRAFANA_ADMIN_PASSWORD`.

## 5. Verify the data source

In Grafana:

1. open **Connections → Data sources**,
2. select `Prometheus`,
3. verify that the URL is `http://prometheus:9090`,
4. use **Save & test** if the button is available,
5. open **Explore**, select Prometheus, and execute the `up` query.

The source is file-managed and has `editable: false`. Change it in the repository, then
restart Grafana.

## 6. Create the first dashboard

Create a `Gmina RAG` folder and a `System overview` dashboard. Minimum panels:

| Panel | PromQL |
|---|---|
| Target availability | `up` |
| Server CPU | `100 * (1 - avg by(instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])))` |
| Server RAM | `100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)` |
| Free disk space | `100 * node_filesystem_avail_bytes / node_filesystem_size_bytes` |
| Raspberry Pi temperature | `rpi_cpu_temperature_celsius` |

After adding application instrumentation, include:

- request count and error ratio,
- request P50/P95,
- retrieval P50/P95,
- answer/abstain decisions,
- LangGraph node durations,
- empty results and answers with citations.

## 7. Version dashboards

Provisioning loads JSON files from `observability/grafana/dashboards`. After preparing a
dashboard:

1. open the dashboard,
2. choose **Share → Export** or **Dashboard settings → JSON model**,
3. save JSON without sensitive information,
4. add the file under `observability/grafana/dashboards`,
5. verify restoration in a new container.

`allowUiUpdates: true` allows UI prototyping, but the exported JSON in Git should become
the source of truth.

## 8. Proposed dashboards

### System overview

- status of API, Qdrant, LLM, Prometheus, and exporters,
- active requests, error ratio, and P95,
- state of `rpi-01` through `rpi-03`,
- GPU utilization, VRAM, and temperature.

### Linux server

- CPU, load, memory, and swap,
- disk space and I/O,
- network traffic, errors, and uptime.

### RAG / LangGraph

- calls per node,
- duration and errors by node,
- retrieval duration,
- retrieved passage count,
- best retrieval score,
- ratio of abstentions and answers with citations.

### GPU / LLM

- GPU utilization and VRAM,
- temperature and power draw,
- LLM latency, tokens/s, and queue,
- model-process restarts.

## 9. Alerts

Every alert in this case study should have a documented operator response. Start with:

- `up == 0` for 2–5 minutes,
- low free disk space,
- high API error ratio,
- persistently high P95 latency,
- LLM restart or unavailability,
- GPU temperature above a threshold derived from the hardware specification.

Do not guess a safe GPU temperature threshold. Determine it after identifying the exact
card model and the manufacturer's guidance.

## 10. Security and backup

- do not expose port 3000 publicly,
- disable anonymous access and user registration,
- use a reverse proxy, TLS, and authentication for permanent remote access,
- do not store passwords in dashboard files,
- version provisioning and dashboards,
- back up `grafana-data` if UI-managed state must be retained.

It should be possible to restore all dashboards from repository files even without a
backup of the Grafana volume.
