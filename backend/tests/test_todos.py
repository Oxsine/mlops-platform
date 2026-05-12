"""Tests for todos API and Obsidian vault sync."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import settings


@pytest.fixture
def vault_dir(tmp_path, monkeypatch):
    """Temporary Obsidian vault root."""
    root = tmp_path / "MyVault"
    root.mkdir()
    monkeypatch.setattr(settings, "OBSIDIAN_VAULT_PATH", str(root))
    monkeypatch.setattr(settings, "OBSIDIAN_VAULT_NAME", "MyVault")
    monkeypatch.setattr(settings, "OBSIDIAN_TODOS_SUBDIR", "MLOps/todos")
    return root


def test_list_todos_empty(client: TestClient):
    r = client.get("/api/todos?project_id=999999")
    assert r.status_code == 200
    assert r.json() == []


def test_todo_crud(client: TestClient):
    r = client.post("/api/projects", json={"name": "P1", "description": ""})
    pid = r.json()["id"]
    r2 = client.post(
        "/api/todos",
        json={
            "project_id": pid,
            "title": "Task A",
            "description": "Body",
            "deadline": "2026-12-31T10:00:00+00:00",
            "completed": False,
        },
    )
    assert r2.status_code == 200
    t = r2.json()
    assert t["title"] == "Task A"
    assert t["project_id"] == pid
    tid = t["id"]

    r3 = client.get(f"/api/todos/{tid}")
    assert r3.status_code == 200
    assert r3.json()["title"] == "Task A"

    r4 = client.get(f"/api/todos?project_id={pid}")
    assert r4.status_code == 200
    assert len(r4.json()) == 1

    r5 = client.put(f"/api/todos/{tid}", json={"completed": True, "title": "Task A done"})
    assert r5.status_code == 200
    assert r5.json()["completed"] is True

    r6 = client.delete(f"/api/todos/{tid}")
    assert r6.status_code == 200
    r7 = client.get(f"/api/todos/{tid}")
    assert r7.status_code == 404


def test_create_todo_writes_vault(client: TestClient, vault_dir: Path):
    r = client.post("/api/projects", json={"name": "PV", "description": ""})
    pid = r.json()["id"]
    r2 = client.post(
        "/api/todos",
        json={"project_id": pid, "title": "In vault", "description": "Note body"},
    )
    assert r2.status_code == 200
    tid = r2.json()["id"]
    rel = f"MLOps/todos/project-{pid}/todo-{tid}.md"
    path = vault_dir / rel.replace("/", "/")  # posix
    path = vault_dir.joinpath(*rel.split("/"))
    assert path.is_file()
    text = path.read_text(encoding="utf-8")
    assert "mlops_todo_id:" in text
    assert str(tid) in text
    assert "In vault" in text
    assert "Note body" in text


def test_sync_from_vault_updates_db(client: TestClient, vault_dir: Path):
    r = client.post("/api/projects", json={"name": "PSync", "description": ""})
    pid = r.json()["id"]
    r2 = client.post("/api/todos", json={"project_id": pid, "title": "Original"})
    tid = r2.json()["id"]

    md_path = vault_dir.joinpath("MLOps", "todos", f"project-{pid}", f"todo-{tid}.md")
    new_body = """---
mlops_todo_id: {tid}
project_id: {pid}
title: From Obsidian
completed: false
---
Edited in vault description
""".format(tid=tid, pid=pid)
    md_path.write_text(new_body, encoding="utf-8")

    sync = client.post(f"/api/todos/sync-from-vault?project_id={pid}")
    assert sync.status_code == 200
    data = sync.json()
    assert data["updated"] >= 1

    r3 = client.get(f"/api/todos/{tid}")
    assert r3.json()["title"] == "From Obsidian"
    assert "Edited in vault" in (r3.json().get("description") or "")


def test_delete_project_removes_todo_files(client: TestClient, vault_dir: Path):
    r = client.post("/api/projects", json={"name": "PDel", "description": ""})
    pid = r.json()["id"]
    r2 = client.post("/api/todos", json={"project_id": pid, "title": "X"})
    tid = r2.json()["id"]
    proj_dir = vault_dir.joinpath("MLOps", "todos", f"project-{pid}")
    assert (proj_dir / f"todo-{tid}.md").is_file()

    client.delete(f"/api/projects/{pid}")
    assert not proj_dir.exists()


def test_sync_from_vault_skips_created_on_write_failure(
    client: TestClient, vault_dir: Path, monkeypatch
):
    from pathlib import Path

    r = client.post("/api/projects", json={"name": "PWriteFail", "description": ""})
    pid = r.json()["id"]
    orphan = vault_dir.joinpath("MLOps", "todos", f"project-{pid}", "orphan.md")
    orphan.parent.mkdir(parents=True, exist_ok=True)
    orphan.write_text(
        f"---\nproject_id: {pid}\ntitle: Orphan\ncompleted: false\n---\n\nbody\n",
        encoding="utf-8",
    )

    orig = Path.write_text
    n = {"c": 0}

    def boom(self, *args, **kwargs):
        p = getattr(self, "name", "")
        if isinstance(p, str) and p.endswith(".md") and "todo-" in p:
            n["c"] += 1
            if n["c"] == 1:
                raise OSError("simulated write failure")
        return orig(self, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", boom)

    sync = client.post(f"/api/todos/sync-from-vault?project_id={pid}")
    assert sync.status_code == 200
    data = sync.json()
    assert data["created"] == 0
    assert data["skipped"] >= 1
    assert any("simulated" in e for e in data["errors"])

    listed = client.get(f"/api/todos?project_id={pid}")
    assert listed.status_code == 200
    assert not any(t["title"] == "Orphan" for t in listed.json())


def test_dashboard_includes_obsidian_flag(client: TestClient):
    r = client.get("/api/system/dashboard")
    assert r.status_code == 200
    data = r.json()
    assert "obsidian_vault_enabled" in data
    assert data["obsidian_vault_enabled"] is False
