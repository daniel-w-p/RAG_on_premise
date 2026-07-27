# Prometheus — instalacja i konfiguracja krok po kroku

> English version: [PROMETHEUS.EN.md](PROMETHEUS.EN.md)

Instrukcja dotyczy docelowego serwera Ubuntu 22.04/24.04 oraz Raspberry Pi OS.
Prometheus działa w kontenerze na serwerze GPU. `node_exporter` działa na serwerze i
każdym Raspberry Pi. Exporter GPU jest opcjonalny do czasu potwierdzenia kompatybilności.

Oficjalne materiały: [instalacja Prometheusa](https://prometheus.io/docs/prometheus/latest/installation/),
[node_exporter](https://prometheus.io/docs/guides/node-exporter/) oraz
[konfiguracja scrape jobs](https://prometheus.io/docs/prometheus/latest/configuration/configuration/).

## 1. Wymagania

Na serwerze:

```bash
docker --version
docker compose version
nvidia-smi
```

Projekt powinien znajdować się w `/opt/gmina-rag`. Polecenia poniżej wykonuj z tego
katalogu, chyba że wskazano inaczej.

## 2. Przygotowanie konfiguracji

```bash
cd /opt/gmina-rag
cp observability/.env.example observability/.env
chmod 600 observability/.env
```

Edytuj `observability/.env`:

```bash
nano observability/.env
```

Na pierwsze uruchomienie wartości `latest` są wygodne, ale po testach zastąp je
konkretnymi tagami obrazów. Pozwala to odtworzyć identyczne środowisko.

## 3. Konfiguracja adresów Raspberry Pi

Edytuj:

```bash
nano observability/prometheus/targets/rpi.yml
```

Zastąp przykładowe adresy stałymi adresami LAN lub nazwami DNS:

```yaml
- targets:
    - 192.168.10.21:9100
    - 192.168.10.22:9100
    - 192.168.10.23:9100
  labels:
    role: kiosk
```

Prometheus obserwuje plik przez `file_sd_configs`, więc prawidłowa zmiana targetów nie
wymaga restartu kontenera.

## 4. Walidacja konfiguracji Prometheusa

Pobierz obraz, a następnie uruchom wbudowane narzędzie `promtool`:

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

Oczekiwany wynik zawiera `SUCCESS`.

## 5. Uruchomienie Prometheusa i node_exporter na serwerze

```bash
docker compose --env-file observability/.env \
  -f docker-compose.observability.yml \
  up -d prometheus node-exporter

docker compose --env-file observability/.env \
  -f docker-compose.observability.yml ps
```

Sprawdź endpointy z serwera:

```bash
curl -fsS http://127.0.0.1:9090/-/ready
curl -fsS http://127.0.0.1:9100/metrics | head
```

Prometheus jest przypięty do localhost. Otwórz tunel SSH opisany w
[`README.PL.md`](README.PL.md), przejdź do `http://127.0.0.1:9090/targets` i sprawdź targety:

- `prometheus` powinien być `UP`,
- `linux-server` powinien być `UP`,
- `gmina-rag-api` pozostanie `DOWN`, dopóki aplikacja nie udostępni `/metrics`,
- Raspberry Pi będą `DOWN` do czasu instalacji exporterów,
- job GPU nie ma targetów przed zakończeniem walidacji DCGM.

## 6. node_exporter na Raspberry Pi

Na każdym Raspberry Pi:

```bash
sudo apt update
sudo apt install -y prometheus-node-exporter
sudo systemctl enable --now prometheus-node-exporter
sudo systemctl status prometheus-node-exporter --no-pager
curl -fsS http://127.0.0.1:9100/metrics | head
```

Sprawdź nazwę pakietu dla używanej wersji Raspberry Pi OS. Alternatywnie zainstaluj
statyczny plik binarny dla `arm64` z oficjalnej strony wydań node_exporter.

Ogranicz port `9100` tak, aby łączył się z nim wyłącznie serwer Prometheusa. Przykład
dla UFW, gdzie `192.168.10.10` jest adresem serwera:

```bash
sudo ufw allow from 192.168.10.10 to any port 9100 proto tcp
```

Z serwera sprawdź każde urządzenie:

```bash
curl -fsS http://192.168.10.21:9100/metrics | head
curl -fsS http://192.168.10.22:9100/metrics | head
curl -fsS http://192.168.10.23:9100/metrics | head
```

## 7. Temperatura Raspberry Pi przez textfile collector

Standardowe metryki node_exporter nie zawsze obejmują temperaturę SoC. Można ją
publikować przez textfile collector.

Utwórz katalog i skrypt na każdym Raspberry Pi:

```bash
sudo install -d -o prometheus -g prometheus /var/lib/prometheus/node-exporter
sudo nano /usr/local/bin/export-rpi-temperature
```

Treść skryptu:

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

Sprawdź parametry usługi:

```bash
systemctl cat prometheus-node-exporter | grep textfile
```

Usługa musi zawierać argument wskazujący katalog textfile, zwykle
`--collector.textfile.directory=/var/lib/prometheus/node-exporter`. Jeżeli pakiet go nie
ustawił, dodaj drop-in systemd zgodnie z konfiguracją swojej dystrybucji. Skrypt uruchamiaj
co minutę przez timer systemd albo cron i sprawdź:

```bash
curl -fsS http://127.0.0.1:9100/metrics | grep rpi_cpu_temperature
```

## 8. Exporter GPU — kontrola zgodności

DCGM Exporter wymaga zgodnej kombinacji GPU, sterownika, DCGM oraz wersji exportera.
NVIDIA zaleca używanie sparowanych wersji DCGM i Exportera oraz sprawdzenie macierzy
wsparcia: [DCGM Exporter installation](https://docs.nvidia.com/datacenter/dcgm/latest/installation/install-dcgm-exporter.html).

Najpierw skonfiguruj NVIDIA Container Toolkit według
[oficjalnej instrukcji](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html):

```bash
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker
docker run --rm --gpus all ubuntu nvidia-smi
```

Następnie uruchom profil testowy:

```bash
docker compose --env-file observability/.env \
  -f docker-compose.observability.yml \
  --profile gpu up -d dcgm-exporter

docker compose --env-file observability/.env \
  -f docker-compose.observability.yml logs --tail=100 dcgm-exporter
```

Sprawdź z sieci Compose:

```bash
docker run --rm --network rag_on_premise_observability \
  curlimages/curl:latest -fsS http://dcgm-exporter:9400/metrics | head
```

Nazwa sieci może różnić się zależnie od nazwy katalogu. Ustal ją przez `docker network ls`.

Jeżeli wymagane metryki są dostępne, zmień `gpu.yml` na:

```yaml
- targets: ["dcgm-exporter:9400"]
  labels:
    device: rtx-4000-ada
    exporter: dcgm
```

Jeżeli DCGM nie obsługuje karty lub potrzebnych pól, zatrzymaj profil i wdroż osobny,
minimalny exporter `nvidia-smi`. Nie obchodź błędu przez nadawanie kontenerowi szerszych
uprawnień bez zrozumienia przyczyny.

## 9. Przeładowanie i diagnostyka

Po zmianie głównego `prometheus.yml`:

```bash
curl -X POST http://127.0.0.1:9090/-/reload
docker compose --env-file observability/.env \
  -f docker-compose.observability.yml logs --tail=100 prometheus
```

Przykładowe zapytania PromQL:

```promql
up
rate(node_cpu_seconds_total{mode!="idle"}[5m])
1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes
100 * (1 - node_filesystem_avail_bytes / node_filesystem_size_bytes)
```

## 10. Backup i aktualizacja

Prometheus używa nazwanego wolumenu `prometheus-data`, retencji 30 dni i limitu 20 GB.
Przed zmianą wersji:

1. zapisz używany tag obrazu,
2. wykonaj snapshot TSDB lub zatrzymaj Prometheusa na czas kopii wolumenu,
3. sprawdź release notes,
4. uruchom `promtool check config`,
5. wykonaj aktualizację i sprawdź `/targets`.

Metryki są danymi operacyjnymi, nie jedynym źródłem wyników eksperymentu. Długoterminowe
wyniki jakości powinny trafiać do MLflow.
