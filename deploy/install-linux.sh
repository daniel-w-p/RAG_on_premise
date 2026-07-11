#!/usr/bin/env bash
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
  echo "Uruchom jako root: sudo bash deploy/install-linux.sh" >&2
  exit 1
fi

APP_DIR=/opt/gmina-rag
APP_USER=gmina-rag
SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

id "$APP_USER" &>/dev/null || useradd --system --home-dir "$APP_DIR" --shell /usr/sbin/nologin "$APP_USER"
install -d -o "$APP_USER" -g "$APP_USER" \
  "$APP_DIR" "$APP_DIR/app" "$APP_DIR/eval" "$APP_DIR/scripts" \
  "$APP_DIR/data/raw" "$APP_DIR/data/models" "$APP_DIR/data/logs" "$APP_DIR/data/qdrant"

# Kopiowanie nie usuwa istniejących danych ani modeli.
cp -a "$SOURCE_DIR/app/." "$APP_DIR/app/"
cp -a "$SOURCE_DIR/eval/." "$APP_DIR/eval/"
cp -a "$SOURCE_DIR/scripts/." "$APP_DIR/scripts/"
cp "$SOURCE_DIR/pyproject.toml" "$SOURCE_DIR/requirements.txt" "$SOURCE_DIR/docker-compose.yml" "$APP_DIR/"
if [[ ! -f "$APP_DIR/.env" ]]; then
  cp "$SOURCE_DIR/deploy/linux.env.example" "$APP_DIR/.env"
fi
chown -R "$APP_USER:$APP_USER" "$APP_DIR/app" "$APP_DIR/eval" "$APP_DIR/scripts" "$APP_DIR/data" "$APP_DIR/.env"
chmod +x "$APP_DIR/scripts/"*.sh

python3 -m venv "$APP_DIR/.venv"
"$APP_DIR/.venv/bin/pip" install --upgrade pip
"$APP_DIR/.venv/bin/pip" install "$APP_DIR"

install -m 0644 "$SOURCE_DIR/deploy/gmina-llm.service" /etc/systemd/system/gmina-llm.service
install -m 0644 "$SOURCE_DIR/deploy/gmina-rag-api.service" /etc/systemd/system/gmina-rag-api.service
systemctl daemon-reload

cat <<EOF
Pliki aplikacji zainstalowano w $APP_DIR.
Następne kroki:
1. Zbuduj llama.cpp z CUDA w $APP_DIR/llama.cpp.
2. Umieść model GGUF jako $APP_DIR/data/models/model.gguf.
3. Uruchom Qdrant: cd $APP_DIR && docker compose up -d qdrant
4. Uruchom usługi: systemctl enable --now gmina-llm gmina-rag-api
EOF
