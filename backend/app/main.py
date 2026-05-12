"""MLOps Platform - Main application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import artifacts, audit, auth, experiments, models, projects, system, todos
from app.database import Base, engine
from app.models import Artifact, AuditEvent, Experiment, Model, Project, Todo, User  # noqa: F401

Base.metadata.create_all(bind=engine)
from app.schema_migrate import ensure_schema

ensure_schema()

app = FastAPI(
    title="MLOps Platform",
    description="Платформа для управления ML-проектами, экспериментами и моделями",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(projects.router, prefix="/api/projects", tags=["projects"])
app.include_router(experiments.router, prefix="/api/experiments", tags=["experiments"])
app.include_router(models.router, prefix="/api/models", tags=["models"])
app.include_router(artifacts.router, prefix="/api/artifacts", tags=["artifacts"])
app.include_router(system.router, prefix="/api/system", tags=["system"])
app.include_router(audit.router, prefix="/api/audit", tags=["audit"])
app.include_router(todos.router, prefix="/api/todos", tags=["todos"])


@app.on_event("startup")
def on_startup():
    from app.config import settings

    if "sqlite" in settings.DATABASE_URL or "test" in settings.DATABASE_URL.lower():
        return  # Skip seed in tests
    try:
        from app.seed import seed_demo_data

        seed_demo_data()
    except Exception as e:
        print(f"Seed skipped (DB may be unavailable): {e}")


@app.get("/")
def root():
    return {"message": "MLOps Platform API", "docs": "/docs"}


@app.get("/health")
def health():
    """Health check for load balancers and monitoring."""
    from sqlalchemy import text

    from app.database import engine

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        return {"status": "unhealthy", "database": "down"}, 503
    return {"status": "healthy", "database": "ok"}
