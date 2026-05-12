"""Чтение/запись заметок задач в каталоге Obsidian vault на сервере."""

from __future__ import annotations

import logging
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional
from urllib.parse import quote

import yaml
from sqlalchemy.orm import Session

from app.config import settings

if TYPE_CHECKING:
    from app.models.todo import Todo

logger = logging.getLogger(__name__)


def vault_configured() -> bool:
    return bool(settings.OBSIDIAN_VAULT_PATH.strip())


def vault_root() -> Optional[Path]:
    if not vault_configured():
        return None
    p = Path(settings.OBSIDIAN_VAULT_PATH).expanduser().resolve()
    if not p.is_dir():
        return None
    return p


def obsidian_vault_display_name() -> str:
    name = settings.OBSIDIAN_VAULT_NAME.strip()
    if name:
        return name
    root = vault_root()
    if root is None and settings.OBSIDIAN_VAULT_PATH.strip():
        return Path(settings.OBSIDIAN_VAULT_PATH.rstrip("/")).name
    if root is None:
        return ""
    return root.name


def _subdir_parts() -> list[str]:
    raw = settings.OBSIDIAN_TODOS_SUBDIR.strip().replace("\\", "/")
    parts = [p for p in raw.split("/") if p]
    for p in parts:
        if p == "." or p == "..":
            raise ValueError("Invalid OBSIDIAN_TODOS_SUBDIR")
    return parts


def _is_under_vault(vault: Path, target: Path) -> bool:
    try:
        target.resolve().relative_to(vault.resolve())
        return True
    except ValueError:
        return False


def convention_relpath(project_id: int, todo_id: int) -> str:
    parts = _subdir_parts() + [f"project-{project_id}", f"todo-{todo_id}.md"]
    return "/".join(parts)


def build_obsidian_open_url(relpath: str) -> Optional[str]:
    if not vault_configured() or not relpath or vault_root() is None:
        return None
    vault_name = obsidian_vault_display_name()
    if not vault_name:
        return None
    file_param = relpath.replace("\\", "/")
    return f"obsidian://open?vault={quote(vault_name)}&file={quote(file_param)}"


def _todo_abs_path(project_id: int, todo_id: int) -> Path:
    vault = vault_root()
    if vault is None:
        raise RuntimeError("Obsidian vault is not available")
    parts = _subdir_parts() + [f"project-{project_id}", f"todo-{todo_id}.md"]
    target = vault.joinpath(*parts).resolve()
    if not _is_under_vault(vault, target):
        raise RuntimeError("Resolved path escapes vault")
    return target


def _project_dir(project_id: int) -> Path:
    vault = vault_root()
    if vault is None:
        raise RuntimeError("Obsidian vault is not available")
    parts = _subdir_parts() + [f"project-{project_id}"]
    target = vault.joinpath(*parts).resolve()
    if not _is_under_vault(vault, target):
        raise RuntimeError("Resolved path escapes vault")
    return target


def _split_frontmatter(content: str) -> tuple[dict[str, Any], str]:
    content = content.lstrip("\ufeff")
    if not content.startswith("---"):
        return {}, content
    segments = content.split("---", 2)
    if len(segments) < 3:
        return {}, content
    try:
        meta = yaml.safe_load(segments[1]) or {}
    except yaml.YAMLError:
        return {}, content
    if not isinstance(meta, dict):
        return {}, content
    body = segments[2].lstrip("\n")
    return meta, body


def _parse_deadline(raw: Any) -> Optional[datetime]:
    if raw is None:
        return None
    if isinstance(raw, datetime):
        if raw.tzinfo is None:
            return raw.replace(tzinfo=timezone.utc)
        return raw
    if isinstance(raw, str):
        s = raw.strip()
        try:
            return datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def format_todo_note(
    *,
    todo_id: int,
    project_id: int,
    title: str,
    deadline: Optional[datetime],
    completed: bool,
    updated_at: Optional[datetime],
    description: Optional[str],
) -> str:
    meta: dict[str, Any] = {
        "mlops_todo_id": todo_id,
        "project_id": project_id,
        "title": title,
        "completed": completed,
    }
    if deadline is not None:
        meta["deadline"] = deadline.isoformat()
    if updated_at is not None:
        meta["updated_at"] = updated_at.isoformat()
    y = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False).strip()
    body = (description or "").strip()
    return f"---\n{y}\n---\n\n{body}\n"


def write_todo_note(todo: Todo) -> Optional[str]:
    """Записать .md для задачи. Возвращает относительный путь или None, если vault выключен."""
    if not vault_configured() or vault_root() is None:
        return None
    text = format_todo_note(
        todo_id=todo.id,
        project_id=todo.project_id,
        title=todo.title,
        deadline=todo.deadline,
        completed=todo.completed,
        updated_at=todo.updated_at,
        description=todo.description,
    )
    path = _todo_abs_path(todo.project_id, todo.id)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    except OSError as e:
        logger.exception("Failed to write Obsidian note: %s", e)
        raise RuntimeError(f"Не удалось записать заметку в vault: {e}") from e
    rel = convention_relpath(todo.project_id, todo.id)
    return rel


def delete_todo_note(project_id: int, todo_id: int) -> None:
    if not vault_configured() or vault_root() is None:
        return
    try:
        path = _todo_abs_path(project_id, todo_id)
    except RuntimeError:
        return
    try:
        if path.is_file():
            path.unlink()
    except OSError as e:
        logger.warning("Failed to delete Obsidian note %s: %s", path, e)


def delete_project_todos_dir(project_id: int) -> None:
    if not vault_configured() or vault_root() is None:
        return
    try:
        d = _project_dir(project_id)
    except RuntimeError:
        return
    try:
        if d.is_dir():
            shutil.rmtree(d, ignore_errors=False)
    except OSError as e:
        logger.warning("Failed to remove project todos dir %s: %s", d, e)


def sync_project_from_vault(
    db: Session,
    project_id: int,
    user_id: Optional[int],
) -> tuple[int, int, int, list[str]]:
    """Импорт .md в БД. Возвращает (updated, created, skipped, errors)."""
    from app.models.todo import Todo

    errors: list[str] = []
    updated = created = skipped = 0
    if not vault_configured() or vault_root() is None:
        return 0, 0, 0, ["Vault не настроен или каталог недоступен"]

    try:
        project_dir = _project_dir(project_id)
    except (RuntimeError, ValueError) as e:
        return 0, 0, 0, [str(e)]

    if not project_dir.is_dir():
        return 0, 0, 0, []

    vault = vault_root()
    assert vault is not None

    for md_path in sorted(project_dir.glob("*.md")):
        try:
            raw = md_path.read_text(encoding="utf-8")
        except OSError as e:
            errors.append(f"{md_path.name}: {e}")
            skipped += 1
            continue

        meta, body = _split_frontmatter(raw)
        fpid = meta.get("project_id")
        if fpid is not None:
            try:
                if int(fpid) != project_id:
                    skipped += 1
                    continue
            except (TypeError, ValueError):
                skipped += 1
                continue

        title_raw = meta.get("title")
        title = (str(title_raw).strip() if title_raw is not None else "") or md_path.stem
        title = title[:500]
        deadline = _parse_deadline(meta.get("deadline"))
        completed = bool(meta.get("completed", False))

        tid_raw = meta.get("mlops_todo_id")
        tid: Optional[int] = None
        if tid_raw is not None:
            try:
                tid = int(tid_raw)
            except (TypeError, ValueError):
                tid = None

        rel = str(md_path.resolve().relative_to(vault)).replace("\\", "/")

        if tid is not None:
            todo = db.query(Todo).filter(Todo.id == tid, Todo.project_id == project_id).first()
            if todo:
                todo.title = title
                todo.description = body.strip() or None
                todo.deadline = deadline
                todo.completed = completed
                todo.vault_relpath = rel
                updated += 1
                continue

        todo = Todo(
            project_id=project_id,
            user_id=user_id,
            title=title,
            description=body.strip() or None,
            deadline=deadline,
            completed=completed,
        )
        db.add(todo)
        db.flush()

        new_rel = convention_relpath(project_id, todo.id)
        todo.vault_relpath = new_rel
        try:
            canonical = _todo_abs_path(project_id, todo.id)
            canonical.parent.mkdir(parents=True, exist_ok=True)
            text = format_todo_note(
                todo_id=todo.id,
                project_id=project_id,
                title=todo.title,
                deadline=todo.deadline,
                completed=todo.completed,
                updated_at=todo.updated_at,
                description=todo.description,
            )
            canonical.write_text(text, encoding="utf-8")
            if md_path.resolve() != canonical.resolve():
                try:
                    md_path.unlink()
                except OSError:
                    pass
        except OSError as e:
            errors.append(f"create todo-{todo.id}: {e}")
            db.delete(todo)
            db.flush()
            skipped += 1
            continue

        created += 1

    return updated, created, skipped, errors
