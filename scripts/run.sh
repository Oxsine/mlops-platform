#!/usr/bin/env bash
# Универсальный скрипт запуска — выбирает docker-compose или docker compose
set -e
cd "$(dirname "$0")/.."

COMPOSE="docker compose"
command -v docker >/dev/null 2>&1 || { echo "Docker не установлен"; exit 1; }
docker compose version >/dev/null 2>&1 || COMPOSE="docker-compose"

case "${1:-up}" in
  up)    $COMPOSE up -d ;;
  down)  $COMPOSE down ;;
  restart) $COMPOSE down && $COMPOSE up -d ;;
  build) $COMPOSE build ;;
  logs)  $COMPOSE logs -f ;;
  *)     $COMPOSE "$@" ;;
esac
