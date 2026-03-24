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

if [[ ! -f "proxy.py" ]]; then
  echo "Не найден proxy.py"
  exit 1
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
  --port "${BACKEND_PORT:-8092}"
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

if [[ -f "run/backend.pid" ]]; then
  pid="$(cat run/backend.pid)"
  if [[ -n "${pid}" ]] && kill -0 "${pid}" 2>/dev/null; then
    echo "Backend уже запущен: PID ${pid}"
  else
    rm -f run/backend.pid
  fi
fi

if [[ -f "run/proxy.pid" ]]; then
  pid="$(cat run/proxy.pid)"
  if [[ -n "${pid}" ]] && kill -0 "${pid}" 2>/dev/null; then
    echo "Proxy уже запущен: PID ${pid}"
    echo "UI/API: http://${HOST}:${PORT}"
    exit 0
  else
    rm -f run/proxy.pid
  fi
fi

nohup "${cmd[@]}" </dev/null > logs/backend.log 2>&1 &
echo $! > run/backend.pid
disown "$(cat run/backend.pid)" 2>/dev/null || true
sleep 3

backend_pid="$(cat run/backend.pid)"
if ! kill -0 "${backend_pid}" 2>/dev/null; then
  echo "Backend не стартовал. Смотрите logs/backend.log"
  exit 1
fi

nohup python3 ./proxy.py </dev/null > logs/proxy.log 2>&1 &
echo $! > run/proxy.pid
disown "$(cat run/proxy.pid)" 2>/dev/null || true
sleep 1

proxy_pid="$(cat run/proxy.pid)"
if ! kill -0 "${proxy_pid}" 2>/dev/null; then
  echo "Proxy не стартовал. Смотрите logs/proxy.log"
  exit 1
fi

echo "Старт выполнен."
echo "Backend PID: ${backend_pid}"
echo "Proxy PID: ${proxy_pid}"
echo "UI/API: http://${HOST}:${PORT}"
