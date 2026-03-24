#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

if [[ ! -f "config.env" ]]; then
  cp config.env.example config.env
fi

source ./config.env

echo "Проверка /v1/models ..."
curl -s "http://${HOST}:${PORT}/v1/models"
echo
echo "Проверка /healthz ..."
curl -s "http://${HOST}:${PORT}/healthz"
echo
