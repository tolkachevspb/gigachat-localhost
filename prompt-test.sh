#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

if [[ ! -f "config.env" ]]; then
  cp config.env.example config.env
fi

source ./config.env

prompt="${1:-Напиши короткое предложение о пользе локальных LLM.}"

payload="$(PROMPT_VALUE="${prompt}" MODEL_ALIAS_VALUE="${MODEL_ALIAS}" python3 - <<'PY'
import json
import os

payload = {
    "model": os.environ["MODEL_ALIAS_VALUE"],
    "messages": [
        {"role": "system", "content": "Ты отвечаешь кратко и по-русски."},
        {"role": "user", "content": os.environ["PROMPT_VALUE"]},
    ],
    "temperature": 0.2,
    "max_tokens": 120,
}
print(json.dumps(payload, ensure_ascii=False))
PY
)"

curl -s "http://${HOST}:${PORT}/v1/chat/completions" \
  -H "Content-Type: application/json" \
  -d "${payload}"
echo
