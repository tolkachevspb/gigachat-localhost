#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

if [[ ! -f "run/llamafile.pid" ]]; then
  echo "PID-файл не найден. Похоже, сервер не запущен."
  exit 0
fi

pid="$(cat run/llamafile.pid)"

if [[ -n "${pid}" ]] && kill -0 "${pid}" 2>/dev/null; then
  kill "${pid}"
  sleep 1
fi

rm -f run/llamafile.pid
echo "Сервер остановлен."
