# Схема базы данных PostgreSQL (MLOps Platform)

Схема соответствует ORM-моделям в `backend/app/models/`. Таблицы создаются при старте backend через `Base.metadata.create_all()` (`backend/app/main.py`).

## ER-диаграмма (Mermaid)

```mermaid
erDiagram
    users ||--o{ projects : "owns (optional)"
    users ||--o{ audit_events : "acts"

    projects ||--o{ experiments : "has"
    projects ||--o{ models : "has"

    experiments ||--o{ experiment_metrics : "logs"
    experiments ||--o{ artifacts : "stores"
    experiments ||--o{ model_versions : "produces"

    models ||--o{ model_versions : "versions"

    artifacts ||--o| model_versions : "linked by artifact_id"

    users {
        int id PK
        string email UK
        string username UK
        string hashed_password
        timestamptz created_at
    }

    projects {
        int id PK
        string name
        text description
        string tags
        int user_id FK
        timestamptz created_at
        timestamptz updated_at
    }

    experiments {
        int id PK
        string name
        int project_id FK
        json parameters
        string dataset_name
        string dataset_version
        string status
        timestamptz created_at
        timestamptz updated_at
    }

    experiment_metrics {
        int id PK
        int experiment_id FK
        string name
        float value
        int step
        timestamptz created_at
    }

    models {
        int id PK
        string name
        int project_id FK
        text description
        timestamptz created_at
    }

    model_versions {
        int id PK
        int model_id FK
        int version
        int experiment_id FK
        json metrics
        json parameters
        int artifact_id FK
        string stage
        timestamptz created_at
    }

    artifacts {
        int id PK
        int experiment_id FK
        string name
        string artifact_type
        string file_path
        int file_size
        timestamptz created_at
    }

    audit_events {
        int id PK
        int user_id FK
        string action
        string entity_type
        int entity_id
        json details
        timestamptz created_at
    }
```

## Внешние ключи

| Откуда | Куда | Поле |
|--------|------|------|
| `projects` | `users` | `user_id` → `users.id` (nullable) |
| `experiments` | `projects` | `project_id` → `projects.id` |
| `experiment_metrics` | `experiments` | `experiment_id` → `experiments.id` |
| `artifacts` | `experiments` | `experiment_id` → `experiments.id` |
| `models` | `projects` | `project_id` → `projects.id` |
| `model_versions` | `models` | `model_id` → `models.id` |
| `model_versions` | `experiments` | `experiment_id` → `experiments.id` (nullable) |
| `model_versions` | `artifacts` | `artifact_id` → `artifacts.id` (nullable) |
| `audit_events` | `users` | `user_id` → `users.id` (nullable) |

## Таблицы

1. **users** — пользователи  
2. **projects** — ML-проекты  
3. **experiments** — эксперименты / запуски  
4. **experiment_metrics** — метрики эксперимента  
5. **artifacts** — метаданные файлов (путь к хранилищу)  
6. **models** — зарегистрированные модели  
7. **model_versions** — версии модели  
8. **audit_events** — журнал аудита  

## Типы SQLAlchemy → PostgreSQL (ориентировочно)

| SQLAlchemy | PostgreSQL |
|------------|------------|
| `Integer` | `INTEGER` |
| `String(n)` | `VARCHAR(n)` |
| `Text` | `TEXT` |
| `Float` | `DOUBLE PRECISION` |
| `JSON` | `JSON` |
| `DateTime(timezone=True)` | `TIMESTAMP WITH TIME ZONE` |

Дополнительные колонки на существующих БД могут добавляться через `backend/app/schema_migrate.py` (`ensure_schema`).
