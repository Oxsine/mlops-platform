#!/bin/sh
# Кросс-платформенный запуск MLOps Platform (Linux, Mac, Git Bash на Windows)
#
#   ./start.sh              — полная пересборка образов и запуск (как «npm run dev», но в Docker)
#   ./start.sh --quick      — только docker compose up (быстро, без пересборки; старый код в образах)
#   ./start.sh --build|-b   — то же, что без флагов (явная пересборка)

set -e
cd "$(dirname "$0")"

echo "MLOps Platform — запуск..."
echo ""

if ! command -v docker >/dev/null 2>&1; then
  echo "Ошибка: Docker не установлен."
  echo "Установите Docker Desktop: https://www.docker.com/products/docker-desktop"
  exit 1
fi

COMPOSE="docker compose"
if ! docker compose version >/dev/null 2>&1; then
  COMPOSE="docker-compose"
fi

# По умолчанию — полная пересборка: иначе после правок в коде UI остаётся старым (в отличие от npm run dev).
QUICK=""
case "${1:-}" in
  --quick|-q) QUICK=1 ;;
  --build|-b) ;;
esac

DO_FULL_BUILD=""
if [ -z "$QUICK" ]; then
  DO_FULL_BUILD=1
fi

if [ -n "$DO_FULL_BUILD" ]; then
  echo "Полная пересборка образов без кеша Docker (изменения из репозитория попадут в контейнеры)."
  echo ""
fi

echo "Запуск сервисов..."
if [ -n "$DO_FULL_BUILD" ]; then
  $COMPOSE build --no-cache
  $COMPOSE up -d --force-recreate
else
  $COMPOSE up -d
fi

wait_url() {
  url="$1"
  label="$2"
  retries="${3:-45}"
  i=1
  while [ "$i" -le "$retries" ]; do
    if curl -fsS "$url" >/dev/null 2>&1; then
      echo "$label готов: $url"
      return 0
    fi
    sleep 2
    i=$((i + 1))
  done
  echo "Ошибка: $label не отвечает: $url"
  return 1
}

echo ""
echo "Проверка доступности сервисов..."
wait_url "http://localhost:8000/health" "Backend health" 45
wait_url "http://localhost:5173" "Frontend" 45

echo ""
echo "Готово! Открываю http://localhost:5173 в браузере..."
case "$(uname -s)" in
  Darwin) open "http://localhost:5173" ;;
  *) xdg-open "http://localhost:5173" 2>/dev/null || true ;;
esac
echo ""
echo "Ссылки:"
echo "  Frontend:  http://localhost:5173"
echo "  API:       http://localhost:8000"
echo "  Swagger:   http://localhost:8000/docs"
echo "  Jupyter:   http://localhost:8888"
echo ""
echo "Важно: если у вас запущен «npm run dev» на порту 5173, в браузере будет dev-сборка, не Docker."
echo "      Остановите dev (Ctrl+C в том терминале), затем обновите страницу."
echo ""
echo "Остановка: $COMPOSE down"
echo "Логи: $COMPOSE logs -f"
if [ -n "$QUICK" ]; then
  echo ""
  echo "Подсказка: после изменения кода запустите ./start.sh без --quick (полная пересборка) или: make rebuild."
fi
