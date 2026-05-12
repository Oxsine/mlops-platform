"""Add columns on existing DBs (SQLite/Postgres) when models gain new fields."""

from sqlalchemy import inspect, text

from app.database import engine


def _add_column_if_missing(table: str, column: str, ddl_sqlite: str, ddl_pg: str) -> None:
    insp = inspect(engine)
    if table not in insp.get_table_names():
        return
    cols = {c["name"] for c in insp.get_columns(table)}
    if column in cols:
        return
    dialect = engine.dialect.name
    with engine.begin() as conn:
        conn.execute(text(ddl_sqlite if dialect == "sqlite" else ddl_pg))


def ensure_schema() -> None:
    _add_column_if_missing(
        "experiments",
        "dataset_name",
        "ALTER TABLE experiments ADD COLUMN dataset_name VARCHAR(255)",
        "ALTER TABLE experiments ADD COLUMN IF NOT EXISTS dataset_name VARCHAR(255)",
    )
    _add_column_if_missing(
        "experiments",
        "dataset_version",
        "ALTER TABLE experiments ADD COLUMN dataset_version VARCHAR(64)",
        "ALTER TABLE experiments ADD COLUMN IF NOT EXISTS dataset_version VARCHAR(64)",
    )
    _add_column_if_missing(
        "model_versions",
        "stage",
        "ALTER TABLE model_versions ADD COLUMN stage VARCHAR(32) DEFAULT 'development'",
        "ALTER TABLE model_versions ADD COLUMN IF NOT EXISTS stage VARCHAR(32) DEFAULT 'development'",
    )
