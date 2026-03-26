#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="${PROJECT_DIR}/bin"
MODELS_DIR="${PROJECT_DIR}/models"
LLAMAFILE_BIN="${BIN_DIR}/llamafile"
PROFILE="${1:-bootstrap}"

require_cmd() {
  local cmd="$1"
  if ! command -v "${cmd}" >/dev/null 2>&1; then
    echo "Не найдена команда: ${cmd}"
    exit 1
  fi
}

for cmd in curl python3 uname; do
  require_cmd "${cmd}"
done

os_name="$(uname -s)"
arch_name="$(uname -m)"

if [[ "${os_name}" != "Darwin" ]]; then
  echo "Этот проект поддерживает только macOS."
  exit 1
fi

if [[ "${arch_name}" != "arm64" ]]; then
  echo "Этот проект рассчитан на Apple Silicon (arm64)."
  echo "Текущая архитектура: ${arch_name}"
  exit 1
fi

mkdir -p "${PROJECT_DIR}/bin" "${PROJECT_DIR}/models" "${PROJECT_DIR}/logs" "${PROJECT_DIR}/run" "${PROJECT_DIR}/downloads"

if [[ ! -f "${PROJECT_DIR}/config.env" ]]; then
  cp "${PROJECT_DIR}/config.env.example" "${PROJECT_DIR}/config.env"
  echo "Создан config.env из config.env.example"
fi

if [[ ! -x "${LLAMAFILE_BIN}" ]]; then
  echo "Скачиваю llamafile v0.10.0"
  curl -fL -C - --progress-bar -o "${LLAMAFILE_BIN}" \
    "https://github.com/mozilla-ai/llamafile/releases/download/0.10.0/llamafile-0.10.0"
  chmod +x "${LLAMAFILE_BIN}"
fi

case "${PROFILE}" in
  bootstrap|q6|recommended)
    "${PROJECT_DIR}/download-model.sh" q6
    ;;
  q8)
    "${PROJECT_DIR}/download-model.sh" q8
    ;;
  *)
    echo "Использование: $0 {bootstrap|q6|q8}"
    exit 1
    ;;
esac

echo
echo "Bootstrap завершен."
echo "Дальше:"
echo "  ./start.sh"
echo "  ./healthcheck.sh"
