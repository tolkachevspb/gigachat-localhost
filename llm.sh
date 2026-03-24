#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

if [[ ! -f "config.env" ]]; then
  cp config.env.example config.env
fi

source ./config.env

cmd="${1:-}"

case "${cmd}" in
  start)
    ./start.sh
    ;;
  stop)
    ./stop.sh
    ;;
  restart)
    ./stop.sh || true
    ./start.sh
    ;;
  health)
    ./healthcheck.sh
    ;;
  status)
    if [[ -f "run/proxy.pid" ]]; then
      pid="$(cat run/proxy.pid)"
      if [[ -n "${pid}" ]] && kill -0 "${pid}" 2>/dev/null; then
        echo "Proxy запущен: PID ${pid}"
        if [[ -f "run/backend.pid" ]]; then
          backend_pid="$(cat run/backend.pid)"
          if [[ -n "${backend_pid}" ]] && kill -0 "${backend_pid}" 2>/dev/null; then
            echo "Backend запущен: PID ${backend_pid}"
          fi
        fi
        echo "UI: http://${HOST}:${PORT}"
        echo "API: http://${HOST}:${PORT}/v1"
        exit 0
      fi
    fi
    echo "Сервер не запущен"
    exit 1
    ;;
  test)
    shift || true
    ./prompt-test.sh "${*:-}"
    ;;
  open)
    open "http://${HOST}:${PORT}"
    ;;
  ui)
    echo "http://${HOST}:${PORT}"
    ;;
  api)
    echo "http://${HOST}:${PORT}/v1"
    ;;
  logs)
    echo "--- proxy.log ---"
    tail -n 30 logs/proxy.log 2>/dev/null || true
    echo
    echo "--- backend.log ---"
    tail -n 30 logs/backend.log 2>/dev/null || true
    ;;
  *)
    cat <<'EOF'
Использование:
  ./llm.sh start
  ./llm.sh stop
  ./llm.sh restart
  ./llm.sh status
  ./llm.sh health
  ./llm.sh test "Ваш prompt"
  ./llm.sh open
  ./llm.sh ui
  ./llm.sh api
  ./llm.sh logs
EOF
    ;;
esac
