# Grafana — instalacja i konfiguracja krok po kroku

> English version: [GRAFANA.EN.md](GRAFANA.EN.md)

Grafana działa w kontenerze i korzysta z provisionowanego źródła Prometheus. Wbudowane
źródło danych Prometheus nie wymaga instalowania pluginu. Oficjalne materiały:
[Grafana w Dockerze](https://grafana.com/docs/grafana/latest/setup-grafana/installation/docker/),
[provisioning](https://grafana.com/docs/grafana/latest/administration/provisioning/) i
[Prometheus data source](https://grafana.com/docs/grafana/latest/datasources/prometheus/).

## 1. Ustawienie hasła administratora

Jeżeli nie wykonano tego przy instalacji Prometheusa:

```bash
cd /opt/gmina-rag
cp observability/.env.example observability/.env
chmod 600 observability/.env
```

Wygeneruj hasło:

```bash
openssl rand -base64 32
```

Wpisz je jako `GRAFANA_ADMIN_PASSWORD` w `observability/.env`. Nie zapisuj pliku `.env`
w Git i nie używaj wartości `CHANGE_ME`.

## 2. Sprawdzenie provisioningu

Repozytorium zawiera:

```text
observability/grafana/provisioning/datasources/prometheus.yml
observability/grafana/provisioning/dashboards/default.yml
observability/grafana/dashboards/
```

Źródło danych używa adresu `http://prometheus:9090`, ponieważ oba kontenery działają
w tej samej sieci Compose. Nie zmieniaj go na `localhost:9090` — wewnątrz kontenera
`localhost` oznacza Grafanę, nie Prometheusa.

## 3. Uruchomienie

```bash
docker compose --env-file observability/.env \
  -f docker-compose.observability.yml \
  up -d prometheus grafana

docker compose --env-file observability/.env \
  -f docker-compose.observability.yml ps

docker compose --env-file observability/.env \
  -f docker-compose.observability.yml logs --tail=100 grafana
```

Grafana jest dostępna wyłącznie na `127.0.0.1:3000` serwera.

## 4. Połączenie przez SSH

Na komputerze administratora:

```bash
ssh -L 3000:127.0.0.1:3000 administrator@ADRES_SERWERA
```

Otwórz `http://127.0.0.1:3000` i zaloguj się wartościami
`GRAFANA_ADMIN_USER` oraz `GRAFANA_ADMIN_PASSWORD`.

## 5. Weryfikacja źródła danych

W Grafanie:

1. przejdź do **Connections → Data sources**,
2. otwórz `Prometheus`,
3. sprawdź, że URL to `http://prometheus:9090`,
4. użyj **Save & test**, jeżeli przycisk jest dostępny,
5. otwórz **Explore**, wybierz Prometheus i wykonaj zapytanie `up`.

Źródło jest zarządzane plikiem i ma `editable: false`. Zmiany wykonuj w repozytorium,
a następnie restartuj Grafanę.

## 6. Pierwszy dashboard

Utwórz folder `Gmina RAG`, a następnie dashboard `System overview`. Minimalne panele:

| Panel | PromQL |
|---|---|
| Dostępność targetów | `up` |
| CPU serwera | `100 * (1 - avg by(instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])))` |
| RAM serwera | `100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)` |
| Wolne miejsce | `100 * node_filesystem_avail_bytes / node_filesystem_size_bytes` |
| Temperatura RPi | `rpi_cpu_temperature_celsius` |

Po dodaniu instrumentacji aplikacji dołącz:

- liczbę żądań i error rate,
- P50/P95 całego zapytania,
- P50/P95 retrievalu,
- decyzje answer/abstain,
- czasy węzłów LangGraph,
- puste wyniki oraz odpowiedzi z cytowaniami.

## 7. Wersjonowanie dashboardów

Provisioning odczytuje pliki JSON z `observability/grafana/dashboards`. Po przygotowaniu
dashboardu:

1. otwórz dashboard,
2. wybierz **Share → Export** lub **Dashboard settings → JSON model**,
3. zapisz JSON bez danych wrażliwych,
4. umieść plik w `observability/grafana/dashboards`,
5. sprawdź odtworzenie w nowym kontenerze.

`allowUiUpdates: true` pozwala prototypować w UI, ale źródłem prawdy po zakończeniu pracy
powinien być wyeksportowany plik JSON w Git.

## 8. Proponowane dashboardy

### System overview

- status API, Qdrant, LLM, Prometheusa i exporterów,
- aktywne zapytania, error rate, P95,
- stan `rpi-01`–`rpi-03`,
- GPU utilization, VRAM i temperatura.

### Linux server

- CPU, load, pamięć, swap,
- przestrzeń i I/O dysków,
- sieć, błędy i uptime.

### RAG / LangGraph

- liczba wywołań każdego węzła,
- czas i błędy według węzła,
- czas retrievalu,
- liczba pobranych fragmentów,
- najlepszy score,
- odsetek odmów i odpowiedzi z cytowaniami.

### GPU / LLM

- GPU utilization i VRAM,
- temperatura i pobór mocy,
- latencja LLM, tokens/s i kolejka,
- restarty procesu modelu.

## 9. Alerty

Alerty w tym case study powinny mieć opisaną reakcję operatora. Zacznij od:

- `up == 0` przez 2–5 minut,
- mała ilość wolnego miejsca,
- wysoki error rate API,
- stale wysoka latencja P95,
- restart lub niedostępność LLM,
- temperatura GPU powyżej progu wynikającego ze specyfikacji sprzętu.

Nie zgaduj bezpiecznego progu temperatury GPU. Ustal go po identyfikacji dokładnego
modelu karty i zaleceń producenta.

## 10. Bezpieczeństwo i backup

- nie wystawiaj portu 3000 publicznie,
- wyłącz rejestrację użytkowników i dostęp anonimowy,
- dla dostępu stałego zastosuj reverse proxy, TLS i uwierzytelnienie,
- nie przechowuj haseł w plikach dashboardów,
- wersjonuj provisioning i dashboardy,
- wykonuj kopię wolumenu `grafana-data`, jeśli stan UI ma być zachowany.

Pełne odtworzenie dashboardów powinno być możliwe z plików repozytorium, nawet bez
kopii wolumenu Grafany.
