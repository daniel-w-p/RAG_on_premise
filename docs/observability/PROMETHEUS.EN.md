# Prometheus — step-by-step installation and configuration

> Wersja polska: [PROMETHEUS.PL.md](PROMETHEUS.PL.md)

This guide targets Ubuntu 22.04/24.04 on the GPU server and Raspberry Pi OS on the kiosk
devices. Prometheus runs in a container on the GPU server. `node_exporter` runs on the
server and every Raspberry Pi. The GPU exporter remains optional until compatibility is
verified.

Official references: [Prometheus installation](https://prometheus.io/docs/prometheus/latest/installation/),
[node_exporter](https://prometheus.io/docs/guides/node-exporter/), and
[scrape configuration](https://prometheus.io/docs/prometheus/latest/configuration/configuration/).

## 1. Requirements

On the server:

```bash
docker --version
docker compose version
nvidia-smi
```

The project should be installed under `/opt/gmina-rag`. Run the commands below from that
directory unless stated otherwise.

## 2. Prepare the configuration

```bash
cd /opt/gmina-rag
cp observability/.env.example observability/.env
chmod 600 observability/.env
nano observability/.env
```

Using `latest` is convenient during the first startup. After validation, replace it with
specific image tags so the environment can be reproduced.

## 3. Configure Raspberry Pi addresses

Edit:

```bash
nano observability/prometheus/targets/rpi.yml
```

Replace the sample addresses with static LAN addresses or DNS names:

```yaml
- targets:
    - 192.168.10.21:9100
    - 192.168.10.22:9100
    - 192.168.10.23:9100
  labels:
    role: kiosk
```

Prometheus watches this file through `file_sd_configs`; a valid target update does not
require a container restart.

## 4. Validate the Prometheus configuration

Pull the images and run the bundled `promtool`:

```bash
set -a
source observability/.env
set +a

docker compose --env-file observability/.env \
  -f docker-compose.observability.yml pull prometheus node-exporter

docker run --rm \
  --entrypoint /bin/promtool \
  -v "$PWD/observability/prometheus:/etc/prometheus:ro" \
  "prom/prometheus:${PROMETHEUS_VERSION}" \
  check config /etc/prometheus/prometheus.yml
```

The expected output includes `SUCCESS`.

## 5. Start Prometheus and server node_exporter

```bash
docker compose --env-file observability/.env \
  -f docker-compose.observability.yml \
  up -d prometheus node-exporter

docker compose --env-file observability/.env \
  -f docker-compose.observability.yml ps
```

Verify from the server:

```bash
curl -fsS http://127.0.0.1:9090/-/ready
curl -fsS http://127.0.0.1:9100/metrics | head
```

Prometheus binds to localhost. Open the SSH tunnel described in
[`README.EN.md`](README.EN.md), browse to `http://127.0.0.1:9090/targets`, and check:

- `prometheus` should be `UP`,
- `linux-server` should be `UP`,
- `gmina-rag-api` remains `DOWN` until the application exposes `/metrics`,
- Raspberry Pi targets remain `DOWN` until their exporters are installed,
- the GPU job has no targets until DCGM validation is complete.

## 6. Install node_exporter on Raspberry Pi

On every Raspberry Pi:

```bash
sudo apt update
sudo apt install -y prometheus-node-exporter
sudo systemctl enable --now prometheus-node-exporter
sudo systemctl status prometheus-node-exporter --no-pager
curl -fsS http://127.0.0.1:9100/metrics | head
```

Confirm the package name for the installed Raspberry Pi OS release. Alternatively,
install the official `arm64` static binary from the node_exporter releases page.

Restrict port `9100` so that only the Prometheus server can connect. Example for UFW,
where `192.168.10.10` is the server address:

```bash
sudo ufw allow from 192.168.10.10 to any port 9100 proto tcp
```

Verify every device from the server:

```bash
curl -fsS http://192.168.10.21:9100/metrics | head
curl -fsS http://192.168.10.22:9100/metrics | head
curl -fsS http://192.168.10.23:9100/metrics | head
```

## 7. Raspberry Pi temperature through the textfile collector

Standard node_exporter metrics do not always include SoC temperature. Publish it through
the textfile collector.

Create the directory and script on every Raspberry Pi:

```bash
sudo install -d -o prometheus -g prometheus /var/lib/prometheus/node-exporter
sudo nano /usr/local/bin/export-rpi-temperature
```

Script content:

```bash
#!/usr/bin/env bash
set -euo pipefail
OUT=/var/lib/prometheus/node-exporter/rpi_temperature.prom
TMP="${OUT}.tmp"
RAW=$(cat /sys/class/thermal/thermal_zone0/temp)
awk -v raw="$RAW" 'BEGIN { printf "rpi_cpu_temperature_celsius %.3f\n", raw / 1000 }' > "$TMP"
chown prometheus:prometheus "$TMP"
mv "$TMP" "$OUT"
```

```bash
sudo chmod 0755 /usr/local/bin/export-rpi-temperature
```

Inspect the service arguments:

```bash
systemctl cat prometheus-node-exporter | grep textfile
```

The service must include a textfile directory argument, usually
`--collector.textfile.directory=/var/lib/prometheus/node-exporter`. If the package does
not define it, add a systemd drop-in appropriate for the distribution. Run the script
every minute using a systemd timer or cron, then verify:

```bash
curl -fsS http://127.0.0.1:9100/metrics | grep rpi_cpu_temperature
```

## 8. GPU exporter compatibility gate

DCGM Exporter requires a supported combination of GPU, driver, DCGM, and exporter.
NVIDIA recommends matching the paired DCGM and exporter versions and checking the
support matrix: [DCGM Exporter installation](https://docs.nvidia.com/datacenter/dcgm/latest/installation/install-dcgm-exporter.html).

First configure NVIDIA Container Toolkit using the
[official guide](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html):

```bash
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker
docker run --rm --gpus all ubuntu nvidia-smi
```

Start the test profile:

```bash
docker compose --env-file observability/.env \
  -f docker-compose.observability.yml \
  --profile gpu up -d dcgm-exporter

docker compose --env-file observability/.env \
  -f docker-compose.observability.yml logs --tail=100 dcgm-exporter
```

Verify it from the Compose network:

```bash
docker run --rm --network rag_on_premise_observability \
  curlimages/curl:latest -fsS http://dcgm-exporter:9400/metrics | head
```

The network name depends on the Compose project name. Check it with `docker network ls`.

If the required metrics are available, change `gpu.yml` to:

```yaml
- targets: ["dcgm-exporter:9400"]
  labels:
    device: rtx-4000-ada
    exporter: dcgm
```

If DCGM does not support the card or required fields, stop the profile and deploy a
small, separate `nvidia-smi` exporter. Do not work around the failure by granting wider
container privileges without understanding the cause.

## 9. Reload and troubleshoot

After changing the main `prometheus.yml`:

```bash
curl -X POST http://127.0.0.1:9090/-/reload
docker compose --env-file observability/.env \
  -f docker-compose.observability.yml logs --tail=100 prometheus
```

Example PromQL:

```promql
up
rate(node_cpu_seconds_total{mode!="idle"}[5m])
1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes
100 * (1 - node_filesystem_avail_bytes / node_filesystem_size_bytes)
```

## 10. Backup and upgrades

Prometheus uses the `prometheus-data` named volume, 30-day retention, and a 20 GB size
limit. Before changing the version:

1. record the active image tag,
2. create a TSDB snapshot or stop Prometheus while copying the volume,
3. read release notes,
4. run `promtool check config`,
5. upgrade and verify `/targets`.

Metrics are operational data, not the sole source of experiment results. Long-term
quality results belong in MLflow.
