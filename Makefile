# MLOps Platform — инструменты для разработки и тестирования
# Использование: make <цель>

# Определение docker-compose (V2 или V1)
COMPOSE := $(shell docker compose version >/dev/null 2>&1 && echo "docker compose" || echo "docker-compose")
COMPOSE_CMD = $(COMPOSE)

.PHONY: help up down restart build rebuild refresh reset-hard ci-local logs status clean dev dev-down seed seed-full demo test package pre-commit-install pre-commit-run doctor open

help:
	@echo "MLOps Platform — команды разработки"
	@echo ""
	@echo "  ./start.sh     — полная пересборка + запуск (по умолчанию; после правок кода)"
	@echo "  ./start.sh --quick — только up, без пересборки (быстро)"
	@echo ""
	@echo "  make up        — запустить все сервисы (Docker)"
	@echo "  make down      — остановить сервисы"
	@echo "  make restart   — перезапустить сервисы"
	@echo "  make build     — собрать образы"
	@echo "  make rebuild   — пересобрать и запустить (после изменений кода)"
	@echo "  make refresh   — безопасно обновить стек (down --remove-orphans + build + up)"
	@echo "  make reset-hard — полная пересборка без кеша и пересоздание контейнеров"
	@echo "  make logs      — показать логи (tail -f)"
	@echo "  make status    — статус контейнеров"
	@echo "  make doctor    — проверка доступности frontend/backend"
	@echo "  make open      — открыть frontend в браузере"
	@echo "  make clean     — остановить и удалить volumes"
	@echo ""
	@echo "Режим разработки (hot reload):"
	@echo "  make dev       — запуск с монтированием исходников"
	@echo "  make dev-down  — остановить dev-режим"
	@echo ""
	@echo "Данные:"
	@echo "  make seed         — добавить демо-проект"
	@echo "  make seed-full    — очистить БД и заполнить: 1 пользователь + 5 проектов (полный сид)"
	@echo "  make demo-project — показательный проект (регрессия) + артефакты из backend/data/samples/"
	@echo "  Образцы и сценарий защиты: backend/data/samples/, backend/data/demo/*.json"
	@echo "  make import-jupyter — добавить Jupyter-проект (path=./notebooks)"
	@echo ""
	@echo "  make test        — pytest (backend)"
	@echo "  make pre-commit-install — установить git-hooks (ruff, gitleaks, commitizen, lizard, xenon)"
	@echo "  make pre-commit-run     — прогнать все хуки по всем файлам"
	@echo "  make ci-local    — пересобрать образы как этап docker в CI (docker compose build)"
	@echo "  Пайплайн CI: .github/workflows/ci.yml (тесты → docker build)"
	@echo "  make package     — создать tar.gz для распространения"
	@echo ""
	@echo "Локальный запуск (без Docker для backend/frontend):"
	@echo "  make local-db  — только PostgreSQL в Docker"
	@echo "  make local     — инструкции для локального запуска"

# === Docker (основной режим) ===

up:
	$(COMPOSE_CMD) up -d
	@$(MAKE) --no-print-directory doctor
	@echo ""
	@echo "Сервисы запущены:"
	@echo "  Frontend:  http://localhost:5173"
	@echo "  API:       http://localhost:8000"
	@echo "  Swagger:   http://localhost:8000/docs"
	@echo "  Jupyter:   http://localhost:8888"

down:
	$(COMPOSE_CMD) down

restart: down up

build:
	$(COMPOSE_CMD) build

rebuild:
	$(COMPOSE_CMD) build --no-cache
	$(COMPOSE_CMD) up -d --force-recreate
	@echo "Пересборка завершена."

refresh:
	$(COMPOSE_CMD) down --remove-orphans
	$(COMPOSE_CMD) build
	$(COMPOSE_CMD) up -d
	@echo "Стек обновлен (контейнеры/образы синхронизированы)."

reset-hard:
	$(COMPOSE_CMD) down --remove-orphans
	$(COMPOSE_CMD) build --no-cache
	$(COMPOSE_CMD) up -d --force-recreate
	@echo "Полный reset выполнен: без кеша, с пересозданием контейнеров."

logs:
	$(COMPOSE_CMD) logs -f

status:
	$(COMPOSE_CMD) ps

doctor:
	@echo "Проверка сервисов..."
	@$(COMPOSE_CMD) ps
	@echo "Ожидание backend health (/health)..."
	@for i in $$(seq 1 45); do \
		if curl -fsS "http://localhost:8000/health" >/dev/null 2>&1; then \
			echo "Backend готов: http://localhost:8000/health"; \
			break; \
		fi; \
		if [ $$i -eq 45 ]; then \
			echo "Ошибка: backend не отвечает на /health за отведенное время."; \
			exit 1; \
		fi; \
		sleep 2; \
	done
	@echo "Ожидание frontend..."
	@for i in $$(seq 1 45); do \
		if curl -fsS "http://localhost:5173" >/dev/null 2>&1; then \
			echo "Frontend готов: http://localhost:5173"; \
			break; \
		fi; \
		if [ $$i -eq 45 ]; then \
			echo "Ошибка: frontend не отвечает за отведенное время."; \
			exit 1; \
		fi; \
		sleep 2; \
	done
	@echo "Swagger: http://localhost:8000/docs"

open:
	@URL="http://localhost:5173"; \
	echo "Открываю $$URL"; \
	if command -v xdg-open >/dev/null 2>&1; then \
		xdg-open "$$URL" >/dev/null 2>&1 || true; \
	elif command -v open >/dev/null 2>&1; then \
		open "$$URL" >/dev/null 2>&1 || true; \
	else \
		echo "Не найдено средство открытия браузера. Откройте URL вручную: $$URL"; \
	fi

clean:
	$(COMPOSE_CMD) down -v
	@echo "Volumes удалены. При следующем up БД будет пустой."

# === Режим разработки (hot reload) ===

dev:
	$(COMPOSE_CMD) -f docker-compose.yml -f docker-compose.dev.yml up
	@echo "Ctrl+C для остановки"

dev-down:
	$(COMPOSE_CMD) -f docker-compose.yml -f docker-compose.dev.yml down

# === Данные ===

seed:
	@$(COMPOSE_CMD) exec backend python -m scripts.seed_demo_project 2>/dev/null || \
		$(COMPOSE_CMD) run --rm backend python -m scripts.seed_demo_project

# Полный сид: монтируем исходники, чтобы не требовалась пересборка образа backend.
seed-full:
	@$(COMPOSE_CMD) exec backend python -m scripts.seed_full_demo 2>/dev/null || \
		$(COMPOSE_CMD) run --rm -v $(PWD)/backend:/app backend python -m scripts.seed_full_demo

demo: seed

demo-project:
	@$(COMPOSE_CMD) exec backend python /app/scripts/create_demo_project.py 2>/dev/null || \
		$(COMPOSE_CMD) run --rm -v $(PWD)/backend:/app -e MLOPS_API=http://backend:8000/api backend python /app/scripts/create_demo_project.py

import-jupyter:
	@test -n "$(path)" || (echo "Использование: make import-jupyter path=./notebooks project_name=\"Название\""; echo "Или: make import-jupyter path=./notebooks project_id=1"; exit 1)
	@test -n "$(project_id)$(project_name)" || (echo "Укажите project_id= или project_name="; exit 1)
	$(COMPOSE_CMD) run --rm -v $(PWD):/workspace -e MLOPS_API=http://backend:8000/api \
		backend python /workspace/jupyter/import_project.py $(path) \
		$(if $(project_id),--project-id $(project_id)) \
		$(if $(project_name),--project-name "$(project_name)")

# === Тесты ===

test: test-backend test-frontend

test-backend:
	$(COMPOSE_CMD) run --rm -e DATABASE_URL=sqlite:///./test.db -e DISABLE_AUTH=1 backend python -m pytest tests/ -v

test-frontend:
	cd frontend && npm run test

pre-commit-install:
	@command -v pre-commit >/dev/null 2>&1 || (echo "Установите: pip install -r requirements-dev.txt"; exit 1)
	pre-commit install

pre-commit-run:
	@command -v pre-commit >/dev/null 2>&1 || (echo "Установите: pip install -r requirements-dev.txt"; exit 1)
	pre-commit run --all-files

ci-local:
	$(COMPOSE_CMD) -f docker-compose.yml build
	@echo "Готово: образы пересобраны (аналог этапа docker-rebuild в CI)."

package:
	./scripts/package.sh

# === Локальный запуск ===

local-db:
	@docker run -d --name mlops-db -p 5432:5432 \
		-e POSTGRES_USER=mlops -e POSTGRES_PASSWORD=mlops -e POSTGRES_DB=mlops \
		postgres:15-alpine 2>/dev/null && echo "PostgreSQL запущен на :5432" || \
		echo "Контейнер mlops-db уже существует. Используйте: docker start mlops-db"

local:
	@echo "Локальный запуск (backend + frontend без Docker):"
	@echo ""
	@echo "1. Запустите БД:  make local-db"
	@echo "2. Backend:       cd backend && source venv/bin/activate && uvicorn app.main:app --reload"
	@echo "3. Frontend:      cd frontend && npm run dev"
	@echo ""
	@echo "URL: http://localhost:5173"
