"""Todos API — задачи с дедлайном и синхронизация с Obsidian vault."""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import nullslast
from sqlalchemy.orm import Session

from app.auth import get_current_user_id, require_auth
from app.config import settings
from app.database import get_db
from app.models.project import Project
from app.models.todo import Todo
from app.schemas.todo import SyncFromVaultResponse, TodoCreate, TodoResponse, TodoUpdate
from app.services.audit import log_audit
from app.services.obsidian_vault import (
    build_obsidian_open_url,
    convention_relpath,
    delete_todo_note,
    sync_project_from_vault,
    vault_configured,
    vault_root,
    write_todo_note,
)

router = APIRouter()


def _todo_response(todo: Todo) -> TodoResponse:
    rel = todo.vault_relpath
    if not rel and vault_configured() and vault_root() is not None:
        try:
            rel = convention_relpath(todo.project_id, todo.id)
        except ValueError:
            rel = todo.vault_relpath
    url = build_obsidian_open_url(rel) if rel else None
    base = TodoResponse.model_validate(todo)
    return base.model_copy(update={"obsidian_open_url": url})


def _get_project_or_404(db: Session, project_id: int) -> Project:
    p = db.query(Project).filter(Project.id == project_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    return p


@router.get("", response_model=list[TodoResponse])
def list_todos(
    db: Session = Depends(get_db),
    project_id: Optional[int] = None,
    completed: Optional[bool] = None,
    due_before: Optional[datetime] = None,
    due_after: Optional[datetime] = None,
    user_id: Optional[int] = Depends(get_current_user_id),
):
    q = db.query(Todo)
    if project_id is not None:
        q = q.filter(Todo.project_id == project_id)
    else:
        owner_id = user_id if user_id is not None else (1 if settings.DISABLE_AUTH else None)
        if owner_id is None:
            raise HTTPException(
                status_code=401,
                detail="Укажите project_id или войдите в систему для списка своих задач.",
            )
        q = q.filter(Todo.user_id == owner_id)
    if completed is not None:
        q = q.filter(Todo.completed == completed)
    if due_before is not None:
        q = q.filter(Todo.deadline.isnot(None), Todo.deadline <= due_before)
    if due_after is not None:
        q = q.filter(Todo.deadline.isnot(None), Todo.deadline >= due_after)
    rows = q.order_by(nullslast(Todo.deadline), Todo.id).all()
    return [_todo_response(t) for t in rows]


@router.post("/sync-from-vault", response_model=SyncFromVaultResponse)
def sync_from_vault(
    project_id: int = Query(..., description="ID проекта"),
    db: Session = Depends(get_db),
    user_id: int = Depends(require_auth),
):
    _get_project_or_404(db, project_id)
    updated, created, skipped, errors = sync_project_from_vault(db, project_id, user_id)
    db.commit()
    log_audit(
        db,
        user_id=user_id,
        action="sync_obsidian_vault",
        entity_type="project",
        entity_id=project_id,
        details={"updated": updated, "created": created, "skipped": skipped},
    )
    db.commit()
    return SyncFromVaultResponse(
        updated=updated,
        created=created,
        skipped=skipped,
        errors=errors,
    )


@router.get("/{todo_id}", response_model=TodoResponse)
def get_todo(todo_id: int, db: Session = Depends(get_db)):
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    return _todo_response(todo)


@router.post("", response_model=TodoResponse)
def create_todo(
    body: TodoCreate,
    db: Session = Depends(get_db),
    user_id: int = Depends(require_auth),
):
    _get_project_or_404(db, body.project_id)
    todo = Todo(
        project_id=body.project_id,
        user_id=user_id,
        title=body.title,
        description=body.description,
        deadline=body.deadline,
        completed=body.completed,
    )
    db.add(todo)
    try:
        db.flush()
        if vault_configured():
            rel = write_todo_note(todo)
            if rel:
                todo.vault_relpath = rel
    except Exception:
        db.rollback()
        raise
    db.commit()
    db.refresh(todo)
    log_audit(
        db,
        user_id=user_id,
        action="create",
        entity_type="todo",
        entity_id=todo.id,
        details={"title": todo.title, "project_id": todo.project_id},
    )
    db.commit()
    return _todo_response(todo)


@router.put("/{todo_id}", response_model=TodoResponse)
def update_todo(
    todo_id: int,
    body: TodoUpdate,
    db: Session = Depends(get_db),
    user_id: int = Depends(require_auth),
):
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(todo, k, v)
    try:
        db.flush()
        if vault_configured():
            rel = write_todo_note(todo)
            if rel:
                todo.vault_relpath = rel
    except Exception:
        db.rollback()
        raise
    db.commit()
    db.refresh(todo)
    log_audit(
        db,
        user_id=user_id,
        action="update",
        entity_type="todo",
        entity_id=todo_id,
        details=body.model_dump(exclude_unset=True),
    )
    db.commit()
    return _todo_response(todo)


@router.delete("/{todo_id}")
def delete_todo(
    todo_id: int,
    db: Session = Depends(get_db),
    user_id: int = Depends(require_auth),
):
    todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    pid, tid = todo.project_id, todo.id
    title = todo.title
    db.delete(todo)
    db.commit()
    delete_todo_note(pid, tid)
    log_audit(
        db,
        user_id=user_id,
        action="delete",
        entity_type="todo",
        entity_id=tid,
        details={"title": title, "project_id": pid},
    )
    db.commit()
    return {"ok": True}
