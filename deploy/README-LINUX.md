# Wdrożenie na osobnym serwerze Linux + RTX 4000 Ada 20 GB

Docelowy serwer uruchamia Qdrant, `llama-server` i FastAPI. Raspberry Pi oraz inne
komputery w LAN łączą się wyłącznie z portem `8080`. Porty `6333` i `8000` pozostają
przypięte do `127.0.0.1`.

## Wymagania

- Ubuntu 24.04 LTS lub zgodny Linux x86_64;
- sterownik NVIDIA oraz działające `nvidia-smi`;
- CUDA toolkit potrzebny do kompilacji `llama.cpp`;
- Docker Engine z wtyczką Compose;
- Python 3.11 lub 3.12, `python3-venv`, kompilator C/C++ i CMake;
- minimum 64 GB RAM oraz NVMe rekomendowane przez założenia projektu.

## Instalacja

```bash
sudo apt update
sudo apt install -y python3 python3-venv git cmake build-essential curl docker.io docker-compose-v2
sudo bash deploy/install-linux.sh

sudo -u gmina-rag git clone https://github.com/ggml-org/llama.cpp /opt/gmina-rag/llama.cpp
sudo -u gmina-rag cmake -S /opt/gmina-rag/llama.cpp -B /opt/gmina-rag/llama.cpp/build \
  -DGGML_CUDA=ON -DCMAKE_BUILD_TYPE=Release
sudo -u gmina-rag cmake --build /opt/gmina-rag/llama.cpp/build --config Release -j"$(nproc)"
```

Model GGUF należy dostarczyć osobno jako `/opt/gmina-rag/data/models/model.gguf`.
Nie jest pobierany automatycznie, ponieważ wybór i licencja modelu wymagają osobnej decyzji.

```bash
cd /opt/gmina-rag
sudo docker compose up -d qdrant
sudo systemctl enable --now gmina-llm gmina-rag-api
curl http://127.0.0.1:8080/health
curl http://127.0.0.1:8000/health
```

## RTX 4000 Ada 20 GB

Konfiguracja startowa używa kontekstu 8192 i trzech równoległych slotów. Faktyczne
zużycie VRAM zależy od modelu, kwantyzacji oraz cache KV. Jeśli wystąpi OOM:

1. ustaw `LLAMA_PARALLEL=1` w `gmina-llm.service`;
2. zmniejsz `LLAMA_CTX_SIZE=4096`;
3. wybierz mniejszą kwantyzację/model;
4. wykonaj `sudo systemctl daemon-reload && sudo systemctl restart gmina-llm`.

Obserwacja:

```bash
watch -n 1 nvidia-smi
journalctl -u gmina-llm -u gmina-rag-api -f
curl http://127.0.0.1:8000/metrics
```

## Firewall i LAN

W firewallu należy dopuścić port `8080/tcp` wyłącznie z podsieci kiosków. Nie należy
udostępniać do LAN ani Internetu portów Qdrant (`6333`) i LLM (`8000`). Adres serwera
w `rpi/kiosk.service` trzeba zastąpić jego stałym adresem LAN lub nazwą DNS.

