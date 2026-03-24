#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

if [[ ! -f "config.env" ]]; then
  cp config.env.example config.env
fi

source ./config.env

mkdir -p bin models logs run

if [[ ! -x "bin/llamafile" ]]; then
  echo "Не найден bin/llamafile. Запустите ./bootstrap.sh bootstrap"
  exit 1
fi

if [[ ! -f "${MODEL_FILE}" ]]; then
  echo "Не найдена модель ${MODEL_FILE}. Запустите ./download-model.sh q6"
  exit 1
fi

if [[ -f "run/llamafile.pid" ]]; then
  pid="$(cat run/llamafile.pid)"
  if [[ -n "${pid}" ]] && kill -0 "${pid}" 2>/dev/null; then
    echo "Сервер уже запущен: PID ${pid}"
    echo "UI/API: http://${HOST}:${PORT}"
    exit 0
  fi
fi

jinja_flag="--jinja"
if [[ "${JINJA}" == "0" ]]; then
  jinja_flag="--no-jinja"
fi

cmd=(
  ./bin/llamafile
  --server
  -m "${MODEL_FILE}"
  --host "${HOST}"
  --port "${PORT}"
  --alias "${MODEL_ALIAS}"
  -c "${CTX_SIZE}"
  -t "${THREADS}"
  -tb "${THREADS_BATCH}"
  -b "${BATCH_SIZE}"
  -ub "${UBATCH_SIZE}"
  -np "${PARALLEL}"
  -ctk "${CACHE_TYPE_K}"
  -ctv "${CACHE_TYPE_V}"
  -fa "${FLASH_ATTN}"
  -ngl "${GPU_LAYERS}"
  "${jinja_flag}"
)

if [[ -n "${CHAT_TEMPLATE:-}" ]]; then
  cmd+=(--chat-template "${CHAT_TEMPLATE}")
fi

if [[ "${CONT_BATCHING}" == "1" ]]; then
  cmd+=(--cont-batching)
fi

if [[ -n "${EXTRA_ARGS:-}" ]]; then
  # shellcheck disable=SC2206
  cmd+=(${EXTRA_ARGS})
fi

nohup "${cmd[@]}" </dev/null > logs/llamafile.log 2>&1 &

echo $! > run/llamafile.pid
disown "$(cat run/llamafile.pid)" 2>/dev/null || true
sleep 2

pid="$(cat run/llamafile.pid)"
if ! kill -0 "${pid}" 2>/dev/null; then
  echo "Старт не удался. Смотрите logs/llamafile.log"
  exit 1
fi

echo "Старт выполнен."
echo "PID: ${pid}"
echo "UI/API: http://${HOST}:${PORT}"
