"""Application configuration."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/.env — всегда от каталога пакета, независимо от cwd при запуске uvicorn
_BACKEND_ROOT = Path(__file__).resolve().parent.parent
_ENV_FILE = _BACKEND_ROOT / ".env"


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # По умолчанию — как `make local-db` / README; для БД только из compose с хоста используйте :5433 в .env
    DATABASE_URL: str = "postgresql://mlops:mlops@localhost:5432/mlops"

    # Auth (DISABLE_AUTH=1 for tests)
    DISABLE_AUTH: bool = False

    # JWT
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # Artifacts storage
    ARTIFACTS_DIR: str = "./artifacts"

    # Остановка всего стека из UI (POST /api/system/shutdown). По умолчанию выключено: нужен явный
    # STACK_SHUTDOWN_COMMAND и обычно docker.sock на backend — см. комментарий в docker-compose.yml.
    ENABLE_STACK_SHUTDOWN: bool = False
    STACK_SHUTDOWN_COMMAND: str = ""

    # Рабочий каталог для subprocess (опционально; для «docker compose down» с хоста — каталог проекта)
    STACK_SHUTDOWN_CWD: str = ""

    # Obsidian: синхронизация задач с vault на диске сервера (пустой путь — только БД)
    # OBSIDIAN_VAULT_PATH — абсолютный путь к корню vault; OBSIDIAN_VAULT_NAME — для obsidian:// (по умолчанию имя каталога)
    OBSIDIAN_VAULT_PATH: str = ""
    OBSIDIAN_VAULT_NAME: str = ""
    OBSIDIAN_TODOS_SUBDIR: str = "MLOps/todos"


settings = Settings()
