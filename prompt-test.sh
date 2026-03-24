#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

if [[ ! -f "config.env" ]]; then
  cp config.env.example config.env
fi

source ./config.env

prompt="${1:-Напиши короткое предложение о пользе локальных LLM.}"

curl -s "http://${HOST}:${PORT}/v1/chat/completions" \
  -H "Content-Type: application/json" \
  -d "{
    \"model\": \"${MODEL_ALIAS}\",
    \"messages\": [
      {\"role\": \"system\", \"content\": \"Ты отвечаешь кратко и по-русски.\"},
      {\"role\": \"user\", \"content\": \"${prompt}\"}
    ],
    \"temperature\": 0.2,
    \"max_tokens\": 120
  }"
echo
