#!/usr/bin/env bash
set -euo pipefail
: "${LLAMA_DIR:=/opt/gmina-rag/llama.cpp}"
: "${MODEL_PATH:=/opt/gmina-rag/data/models/model.gguf}"
: "${LLAMA_HOST:=127.0.0.1}"
: "${LLAMA_PORT:=8000}"
: "${LLAMA_CTX_SIZE:=8192}"
: "${LLAMA_PARALLEL:=3}"
: "${LLAMA_THREADS:=16}"

if [[ ! -x "$LLAMA_DIR/build/bin/llama-server" ]]; then
  echo "Brak programu: $LLAMA_DIR/build/bin/llama-server" >&2
  exit 1
fi
if [[ ! -r "$MODEL_PATH" ]]; then
  echo "Brak modelu: $MODEL_PATH" >&2
  exit 1
fi

# RTX 4000 Ada 20 GB: wszystkie możliwe warstwy na GPU, 8k kontekstu i maks. 3 sloty.
# Przy OOM najpierw zmniejsz LLAMA_PARALLEL do 1, potem LLAMA_CTX_SIZE do 4096.
exec "$LLAMA_DIR/build/bin/llama-server" \
  --model "$MODEL_PATH" \
  --host "$LLAMA_HOST" \
  --port "$LLAMA_PORT" \
  --n-gpu-layers 999 \
  --ctx-size "$LLAMA_CTX_SIZE" \
  --parallel "$LLAMA_PARALLEL" \
  --threads "$LLAMA_THREADS" \
  --flash-attn on \
  --metrics

