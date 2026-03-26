#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODELS_DIR="${PROJECT_DIR}/models"
PROFILE="${1:-q6}"
HF_REVISION="a7bdb997a7c39391b8da2115682a89e209563ade"

mkdir -p "${MODELS_DIR}"

download() {
  local url="$1"
  local dest="$2"
  echo "Скачиваю $(basename "${dest}")"
  curl -fL -C - --progress-bar -o "${dest}" "${url}"
}

case "${PROFILE}" in
  q6|bootstrap|recommended)
    download \
      "https://huggingface.co/ai-sage/GigaChat3-10B-A1.8B-GGUF/resolve/${HF_REVISION}/GigaChat3-10B-A1.8B-q6_k.gguf?download=true" \
      "${MODELS_DIR}/GigaChat3-10B-A1.8B-q6_k.gguf"
    ;;
  q8)
    download \
      "https://huggingface.co/ai-sage/GigaChat3-10B-A1.8B-GGUF/resolve/${HF_REVISION}/GigaChat3-10B-A1.8B-q8_0.gguf?download=true" \
      "${MODELS_DIR}/GigaChat3-10B-A1.8B-q8_0.gguf"
    ;;
  *)
    echo "Использование: $0 {q6|q8}"
    exit 1
    ;;
esac
