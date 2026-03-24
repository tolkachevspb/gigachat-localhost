#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

stopped=0

for pid_file in run/proxy.pid run/backend.pid run/llamafile.pid; do
  if [[ -f "${pid_file}" ]]; then
    pid="$(cat "${pid_file}")"
    if [[ -n "${pid}" ]] && kill -0 "${pid}" 2>/dev/null; then
      kill "${pid}" 2>/dev/null || true
      stopped=1
    fi
    rm -f "${pid_file}"
  fi
done

if [[ "${stopped}" == "1" ]]; then
  sleep 1
  echo "Сервер остановлен."
else
  echo "PID-файлы не найдены. Похоже, сервер не запущен."
fi
