"""System stats API - CPU, memory, dashboard stats."""

import subprocess
import time

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth import require_auth
from app.config import settings
from app.database import get_db
from app.models import Experiment, Model, Project
from app.models.audit import AuditEvent
from app.services.audit import log_audit
from app.services.obsidian_vault import vault_configured, vault_root

router = APIRouter()


@router.get("/dashboard")
def get_dashboard_stats(db: Session = Depends(get_db)):
    """Aggregated stats for dashboard."""
    projects_count = db.query(func.count(Project.id)).scalar() or 0
    experiments_count = db.query(func.count(Experiment.id)).scalar() or 0
    models_count = db.query(func.count(Model.id)).scalar() or 0
    audit_count = db.query(func.count(AuditEvent.id)).scalar() or 0
    return {
        "projects": projects_count,
        "experiments": experiments_count,
        "models": models_count,
        "audit_events": audit_count,
        "obsidian_vault_enabled": vault_configured() and vault_root() is not None,
    }


@router.get("/stats")
def get_system_stats():
    """Return CPU, memory, disk usage (server/container)."""
    try:
        import psutil

        cpu = psutil.cpu_percent(interval=0.5)
        mem = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        return {
            "cpu_percent": round(cpu, 1),
            "memory_percent": round(mem.percent, 1),
            "memory_used_gb": round(mem.used / (1024**3), 2),
            "memory_total_gb": round(mem.total / (1024**3), 2),
            "disk_percent": round(disk.percent, 1),
            "disk_used_gb": round(disk.used / (1024**3), 2),
            "disk_total_gb": round(disk.total / (1024**3), 2),
        }
    except ImportError:
        return {
            "cpu_percent": 0,
            "memory_percent": 0,
            "memory_used_gb": 0,
            "memory_total_gb": 0,
            "disk_percent": 0,
            "disk_used_gb": 0,
            "disk_total_gb": 0,
        }


class ShutdownInfoResponse(BaseModel):
    """Информация для виджета остановки в UI."""

    server_shutdown_enabled: bool = Field(
        description="True если POST /shutdown выполнит STACK_SHUTDOWN_COMMAND на сервере"
    )
    cli_docker_compose: str = Field(description="Команда для остановки стека в каталоге проекта")
    cli_make: str = Field(description="Альтернатива через Makefile")


@router.get("/shutdown-info", response_model=ShutdownInfoResponse)
def get_shutdown_info():
    """Публично: подсказки для CLI и флаг серверной остановки."""
    cmd = settings.STACK_SHUTDOWN_COMMAND.strip()
    enabled = settings.ENABLE_STACK_SHUTDOWN and bool(cmd)
    return ShutdownInfoResponse(
        server_shutdown_enabled=enabled,
        cli_docker_compose="docker compose down",
        cli_make="make down",
    )


class ShutdownRequest(BaseModel):
    confirm: bool = Field(False, description="Должно быть true — защита от случайного клика")


def _run_shutdown_command() -> None:
    time.sleep(0.4)
    cwd = settings.STACK_SHUTDOWN_CWD.strip() or None
    subprocess.run(
        settings.STACK_SHUTDOWN_COMMAND,
        shell=True,
        cwd=cwd,
        check=False,
    )


@router.post("/shutdown")
def shutdown_stack(
    body: ShutdownRequest,
    background_tasks: BackgroundTasks,
    user_id: int = Depends(require_auth),
    db: Session = Depends(get_db),
):
    """Остановка стека по команде из настроек (только если ENABLE_STACK_SHUTDOWN). Требует авторизацию."""
    if not body.confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Укажите confirm: true для подтверждения остановки.",
        )
    cmd = settings.STACK_SHUTDOWN_COMMAND.strip()
    if not settings.ENABLE_STACK_SHUTDOWN or not cmd:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Серверная остановка отключена. Выполните в терминале в каталоге проекта: "
                "docker compose down (или make down)."
            ),
        )
    log_audit(
        db,
        user_id=user_id,
        action="stack_shutdown",
        entity_type="system",
        entity_id=None,
        details={"command": cmd[:200]},
    )
    db.commit()
    background_tasks.add_task(_run_shutdown_command)
    return {
        "status": "scheduled",
        "message": "Команда остановки запланирована. Сервисы скоро остановятся.",
    }
