#!/usr/bin/env bash
# Пересборка после изменений кода (обходит ошибку ContainerConfig в docker-compose v1)
set -e
cd "$(dirname "$0")/.."

COMPOSE="docker compose"
docker compose version >/dev/null 2>&1 || COMPOSE="docker-compose"

echo "Останавливаем контейнеры..."
$COMPOSE down 2>/dev/null || true

echo "Удаляем старые контейнеры (обход ContainerConfig)..."
docker rm -f mlops-platform_backend_1 mlops-platform_frontend_1 mlops-platform_jupyter_1 2>/dev/null || true

echo "Сборка и запуск..."
$COMPOSE up -d --build

echo ""
echo "Готово. http://localhost:5173"
