# MLOps Platform

Платформа для управления ML-проектами, экспериментами и моделями.

## Быстрый старт (все платформы)

**Требование:** [Docker Desktop](https://www.docker.com/products/docker-desktop) (Windows, Mac, Linux)

| Платформа | Действие |
|-----------|----------|
| **Windows** | Двойной клик по `start.bat` или в PowerShell: `.\start.ps1` |
| **Mac / Linux** | В терминале: `./start.sh` |
| **Любая** | `make up` (с проверкой готовности) или `docker compose up -d` |

Откройте в браузере: **http://localhost:5173** (или выполните `make open`)

**После правок в коде** пересоберите образы, иначе UI/бэкенд останутся старыми: `./start.sh --build`, `start.bat --build` / `.\start.ps1 -Build`, или `make rebuild`. Если интерфейс всё равно старый: `docker compose build --no-cache frontend` (принудительная пересборка без кеша Docker).
**На экране регистрации** в свежей сборке под заголовком есть строка «без почты» и тег сборки (например `login-no-email-2026`). Если видите поле Email или только старый текст — браузер или контейнер ещё отдаёт прежний `index.html`/JS.

---

## Передача пользователю

1. Создать архив: `./scripts/package.sh` → получите `mlops-platform-YYYYMMDD.tar.gz`
2. Пользователь распаковывает архив
3. Пользователь запускает `start.sh` (Mac/Linux) или `start.bat` (Windows)
4. Открывает http://localhost:5173

---

## Структура проекта

```
├── backend/          # FastAPI backend
├── frontend/         # React + Vite frontend
├── sdk/              # Python SDK для логирования
├── jupyter/          # JupyterLab + примеры ноутбуков
├── scripts/          # Скрипты запуска (run.sh, rebuild.sh)
├── Makefile          # Команды разработки
└── docker-compose.yml
```

## Запуск на Linux

### Инструменты разработки (Makefile)

**pre-commit** (как в keenetix: Ruff, Commitizen на `commit-msg`, Gitleaks, Lizard, Xenon): после `pip install -r requirements-dev.txt` выполните `make pre-commit-install`. Проверка вручную: `make pre-commit-run`.

```bash
make help      # список команд
make up        # запустить
make down      # остановить
make restart   # перезапустить
make rebuild   # пересобрать после изменений кода
make logs      # логи
make doctor    # проверить доступность frontend/backend
make open      # открыть frontend в браузере
make dev       # режим разработки (hot reload)
make seed      # добавить демо-проект
```

### Способ A: Docker (проще всего)

| Шаг | Действие | Команда |
|-----|----------|---------|
| 1 | Установить Docker | `sudo apt install docker.io docker-compose` (Ubuntu) |
| 2 | Добавить себя в группу docker | `sudo usermod -aG docker $USER` |
| 3 | Применить группу (или перелогиниться) | `newgrp docker` |
| 4 | Перейти в папку проекта | `cd /path/to/mlops-platform` |
| 5 | Запустить приложение | `make up` или `docker-compose up -d` |
| 6 | Проверить готовность | `make doctor` |
| 7 | Открыть в браузере | `make open` или http://localhost:5173 |

**Остановка:** `make down` или `docker-compose down`

**Режим разработки (hot reload):** `make dev` — backend и frontend перезагружаются при изменении файлов.

**Пересборка:** после изменений в коде используйте `make rebuild` или `./scripts/rebuild.sh` (если docker-compose v1 выдаёт ошибку ContainerConfig).

---

### Способ B: Локальный запуск (без Docker для backend/frontend)

| Шаг | Действие | Команда |
|-----|----------|---------|
| 1 | Установить зависимости | `sudo apt install python3 python3-venv python3-pip nodejs npm` |
| 2 | Запустить PostgreSQL (Docker) | `docker run -d --name mlops-db -p 5432:5432 -e POSTGRES_USER=mlops -e POSTGRES_PASSWORD=mlops -e POSTGRES_DB=mlops postgres:15-alpine` |
| 3 | Перейти в backend | `cd backend` |
| 4 | Создать venv и установить пакеты | `python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt` |
| 5 | Запустить backend | `uvicorn app.main:app --reload --host 0.0.0.0` |
| 6 | В новом терминале: перейти в frontend | `cd frontend` |
| 7 | Установить и запустить frontend | `npm install && npm run dev` |
| 8 | Открыть в браузере | http://localhost:5173 |

---

### Ссылки после запуска

| Сервис | URL |
|--------|-----|
| Интерфейс (Frontend) | http://localhost:5173 |
| API (Backend) | http://localhost:8000 |
| Документация API | http://localhost:8000/docs |
| JupyterLab | http://localhost:8888 |

При первом запуске создаются демо-данные: 2 проекта с экспериментами и моделями. К первому эксперименту CV-проекта добавляются файлы-артефакты из каталога `backend/data/samples/` (лог, yaml, csv, заглушка чекпоинта), если каталог присутствует в образе.

**Файлы для защиты и демо:** `backend/data/samples/` (CSV, логи, конфиги), `backend/data/demo/defense_brief.json` (сценарий показа), `backend/data/demo/seed_catalog.json` (что создаёт сид).

**Показательный проект** (регрессия): `make demo-project` — создаёт проект через API и прикрепляет `housing_toy.csv` и `training.log` к лучшему эксперименту (нужен заголовок `X-API-Key`, по умолчанию тот же `SECRET_KEY`, что у backend).

**Импорт Jupyter-проекта**: `make import-jupyter path=./notebooks project_name="Название"`

### Порты и компоненты

| Компонент | Порт | Описание |
|-----------|------|----------|
| Frontend (Vite) | 5173 | SPA, проксирует запросы `/api/*` на backend |
| Backend (FastAPI) | 8000 | REST API, Swagger UI на `/docs` |
| PostgreSQL | 5432 | База данных (только при локальном запуске) |

При локальном запуске backend подключается к БД по `localhost:5432`. Переменная `DATABASE_URL` по умолчанию: `postgresql://mlops:mlops@localhost:5432/mlops`. При необходимости создайте `backend/.env` по образцу `backend/.env.example`.

---

## Авторизация

При первом запуске зарегистрируйтесь на странице /login. Для создания и изменения данных (проекты, эксперименты, модели) требуется авторизация:
- **UI:** войдите на странице /login (или зарегистрируйтесь)
- **SDK/API:** передайте `api_key` в MLOpsClient или заголовок `X-API-Key` (значение из `SECRET_KEY` в .env)

## Примеры использования

### Сценарий в веб-интерфейсе

1. Откройте http://localhost:5173 → **Вход** → зарегистрируйтесь или войдите.
2. **Проекты** → создайте проект или откройте демо-проект.
3. В карточке проекта создайте **эксперимент**, откройте его и просмотрите **метрики** (если логировали через SDK).
4. **Модели** → зарегистрируйте модель и **версию**, при необходимости смените **стадию** (development → production).
5. **Dashboard** — сводка по сущностям и нагрузке; **Аудит** — кто и что менял (нужна авторизация).

### HTTP API (`curl`)

Подставьте свой `project_id` (список: `GET /api/projects`). Для записи нужен **JWT** после регистрации/входа или заголовок **`X-API-Key: <SECRET_KEY>`** из `backend/.env`.

Регистрация и сохранение токена:

```bash
BASE=http://localhost:8000
TOKEN=$(curl -s -X POST "$BASE/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{"username":"mluser","password":"yourpassword12"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")
# Почта необязательна; при необходимости: "email":"you@example.com"
# или /api/auth/login с телом {"username":"mluser","password":"yourpassword"}
```

Создать проект и эксперимент, залогировать метрики:

```bash
curl -s -X POST "$BASE/api/projects" \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"name":"Демо","description":"Из curl"}'

# project_id из ответа, например 3:
PID=3
EXP=$(curl -s -X POST "$BASE/api/experiments" \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d "{\"project_id\":$PID,\"name\":\"run-a\",\"parameters\":{\"lr\":0.01},\"dataset_name\":\"iris\",\"dataset_version\":\"v1\"}")
EID=$(echo "$EXP" | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")

curl -s -X POST "$BASE/api/experiments/$EID/metrics" \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '[{"name":"loss","value":0.42,"step":1},{"name":"accuracy","value":0.91,"step":1}]'

curl -s -X PUT "$BASE/api/experiments/$EID" \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"status":"completed"}'
```

Сравнить несколько экспериментов одного проекта (достаточно знать их `id`; авторизация не обязательна):

```bash
curl -s -X POST "$BASE/api/experiments/compare" \
  -H "Content-Type: application/json" \
  -d '{"experiment_ids":[1,2,3]}'
```

Тот же сценарий с **API-ключом** (значение как в `SECRET_KEY`):

```bash
curl -s -X POST "$BASE/api/experiments" \
  -H "X-API-Key: your-secret-key-change-in-production" \
  -H "Content-Type: application/json" \
  -d '{"project_id":1,"name":"api-key-run","parameters":{"epochs":10}}'
```

Загрузка артефакта (файл привязывается к `experiment_id`):

```bash
curl -s -X POST "$BASE/api/artifacts" \
  -H "Authorization: Bearer $TOKEN" \
  -F "experiment_id=1" -F "artifact_type=model" \
  -F "file=@./model.onnx"
```

### Python SDK

Установка из каталога проекта: `pip install -e ./sdk` (или добавьте `sdk/` в `PYTHONPATH`).

Базовый цикл:

```python
from mlops_client import MLOpsClient

client = MLOpsClient(tracking_uri="http://localhost:8000", api_key="your-secret-key")
exp_id = client.create_experiment(
    project_id=1,
    name="exp-001",
    parameters={"lr": 0.001},
    dataset_name="my_dataset",
    dataset_version="sha256:abc123",
)
client.log_metrics(exp_id, {"loss": 0.5, "accuracy": 0.9}, step=1)
client.set_experiment_status(exp_id, "completed")
```

Контекстный менеджер (статус `completed` / `failed` выставляется автоматически):

```python
with client.active_experiment(1, "exp-ctx", parameters={"batch_size": 32}) as eid:
    client.log_metrics(eid, {"loss": 0.3}, step=0)
    # при исключении эксперимент получит status=failed
```

Сравнение запусков и стадия версии модели:

```python
report = client.compare_experiments([1, 2, 3])  # один project_id
# client.set_model_version_stage(model_id=1, version_id=1, stage="production")
```

Загрузка файла:

```python
info = client.upload_artifact(exp_id, "/path/to/weights.pt", artifact_type="checkpoint")
```

**Примечание:** `project_id` возьмите из UI или из `GET /api/projects`. Для `api_key` используйте `SECRET_KEY` из `backend/.env` контейнера/локального окружения.

### Jupyter

Запуск: `docker compose up -d jupyter` → http://localhost:8888

В `jupyter/notebooks/` есть `mlops_example.ipynb`. Внутри Docker указывайте `tracking_uri="http://backend:8000"` и при необходимости тот же `SECRET_KEY` в клиенте.

## Функциональность для дипломной работы

Платформа покрывает типичные темы MLOps-выпускных работ:

| Тема | Реализация |
|------|------------|
| **Experiment tracking** | Эксперименты, параметры, метрики по шагам, сравнение запусков (график + таблица через API) |
| **Data lineage** | Поля `dataset_name` / `dataset_version` у эксперимента, отображение в UI и в ответе `POST /api/experiments/compare` |
| **Model registry** | Регистрация моделей и версий, привязка к эксперименту и метрикам |
| **Lifecycle модели** | Стадии версии: `development`, `staging`, `production`, `archived` (смена через UI или `PATCH /api/models/{id}/versions/{version_id}`) |
| **Аудит и воспроизводимость** | Журнал `audit_events`: кто создал/изменил проекты, эксперименты, версии моделей, когда логировались метрики (`GET /api/audit/events`) |
| **Наблюдаемость** | Dashboard: агрегаты по сущностям, счётчик аудита, метрики хоста (CPU/RAM/диск) |
| **SDK** | `MLOpsClient`: `compare_experiments`, `set_model_version_stage`, расширенный `create_experiment` с датасетом |

Демо-данные: у первого эксперимента в проекте «Image Classification» указан датасет `cifar10@v1`, у первой версии модели — стадия `production`.

### Методические указания к ВКР (файл `Методические_рекомендации_к_ВКР_2024_АСТ_обновлен.docx`) и этот проект

Требования из методички в первую очередь относятся к **оформлению печатного текста ВКР** (шрифт Times New Roman 14, поля А4, оглавление, нумерация страниц с введения, приложения отдельно и т.д.). Их нужно соблюдать в редакторе при подготовке `.docx`, а не в коде. Черновик пояснительной записки по этому проекту (структура по аналогии с курсовой-образцом): **`docs/ВКР_mlops-platform.md`** — перенести в Word и сверстать по методичке. Ниже — как **репозиторий** поддерживает **содержание и структуру** работы по той же методичке.

**Объём и скелет текста (разделы II и IV методички):** введение (актуальность, цель, задачи, объект, предмет); глава 1 — теория (до ~15 стр.); глава 2 — практика (до ~18 стр.) с этапами практической части; заключение без рисунков и таблиц (до 2 стр.); список литературы по приложению 7; приложения оформляются отдельно. Это заполняется вами в тексте диплома; здесь — привязка к артефактам.

**Практическая часть по методичке (четыре этапа) и материалы в репозитории**

| Этап | Смысл по методичке | Где это в проекте |
|------|-------------------|-------------------|
| 1. Организационный | Цель и задачи практики, план, методы, исходные данные | `README` (запуск, порты), `Makefile`, `docker-compose.yml`, `backend/.env.example` — описание среды и способа развёртывания |
| 2. Интерпретация результатов | Обработка и анализ результатов по плану | Сравнение экспериментов (`POST /api/experiments/compare`), метрики, отчёты в UI; примеры в разделе «HTTP API» и Python SDK |
| 3. Формирующий | Продукты деятельности: планы, карты, фото/видео, рекомендации | Рабочий стенд в Docker, сценарий показа `backend/data/demo/defense_brief.json`, демо-артефакты `backend/data/samples/`, ноутбук `jupyter/notebooks/mlops_example.ipynb`, диаграммы `docs/diagrams/` |
| 4. Оценочный | Самоанализ деятельности с учётом ДЭ | В тексте ВКР; опорные пункты для формулировок — критерии из таблицы «Функциональность для дипломной работы», журнал аудита `GET /api/audit/events`, метрики на Dashboard |

**Теоретическая глава:** объекты для обзора литературы и стандартов — MLOps, учёт экспериментов, жизненный цикл моделей, контейнеризация (Docker), API и безопасность доступа; предмет можно сузить до «процесс учёта экспериментов и моделей в рамках веб-платформы на FastAPI/React».

**Иллюстрации для текста ВКР (раздел V методички):** крупные таблицы и схемы (>2/3 листа А4) методичка рекомендует выносить в приложение; компактные — в основной текст. Для **диаграмм** в работе указано выводить область с **белым фоном** — при экспорте графиков из UI или из отчётов следите за фоном. Схемы можно подготовить в `docs/diagrams/` (`*.drawio`). Нумерация рисунков по разделам и ссылки из текста — при вёрстке диплома в Word.

**Презентация к защите (раздел VI методички):** ориентир **~20 слайдов**; простой шаблон, не более трёх цветов; шрифт на слайде **18–72 pt**; обязательные блоки: титульный с полным названием учреждения по уставу, тема, ФИО студента и руководителя; слайды по этапам и результатам практической части; заключительный слайд. Логику показа можно опереть на `defense_brief.json` (шаги по UI и API).

**Итоговая оценка (критерии из методички):** на защите учитываются владение материалом, оформление работы, презентабельность, дискуссия, отзывы, ДЭ — к проекту это требует работоспособного демо, аккуратных слайдов и соответствия оформления тексту по файлy методички.

## API

| Метод | Endpoint | Описание |
|-------|----------|----------|
| GET | /api/projects | Список проектов |
| POST | /api/projects | Создать проект |
| GET | /api/projects/{id} | Получить проект |
| GET | /api/experiments?project_id= | Список экспериментов |
| POST | /api/experiments | Создать эксперимент |
| POST | /api/experiments/compare | Сравнить эксперименты (сводные метрики, lineage) |
| POST | /api/experiments/{id}/metrics | Логировать метрики |
| GET | /api/models?project_id= | Список моделей |
| POST | /api/models/{id}/versions | Зарегистрировать версию модели |
| PATCH | /api/models/{id}/versions/{version_id} | Сменить стадию версии |
| GET | /api/audit/events | Журнал аудита (требуется авторизация) |
| POST | /api/artifacts | Загрузить артефакт |
| GET | /health | Health check (мониторинг) |

Полная документация: http://localhost:8000/docs

## Тесты

```bash
# Backend (через Docker)
make test-backend

# Frontend
cd frontend && npm install && npm run test

# Все тесты
make test
```

Backend: pytest, SQLite для изоляции. Frontend: Vitest + React Testing Library.
