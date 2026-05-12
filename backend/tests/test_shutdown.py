"""Shutdown / system widget API."""

import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_shutdown.db")
os.environ["DISABLE_AUTH"] = "1"

from fastapi.testclient import TestClient

from app.config import settings
from app.database import Base, engine
from app.main import app


def test_shutdown_info_public():
    Base.metadata.create_all(bind=engine)
    try:
        with TestClient(app) as client:
            r = client.get("/api/system/shutdown-info")
            assert r.status_code == 200
            j = r.json()
            assert "cli_docker_compose" in j
            assert "cli_make" in j
            assert j["server_shutdown_enabled"] in (True, False)
    finally:
        Base.metadata.drop_all(bind=engine)


def test_shutdown_requires_confirm():
    Base.metadata.create_all(bind=engine)
    try:
        with TestClient(app) as client:
            r = client.post("/api/system/shutdown", json={"confirm": False})
            assert r.status_code == 400
    finally:
        Base.metadata.drop_all(bind=engine)


def test_shutdown_forbidden_when_disabled():
    Base.metadata.create_all(bind=engine)
    try:
        with TestClient(app) as client:
            r = client.post("/api/system/shutdown", json={"confirm": True})
            assert r.status_code == 403
    finally:
        Base.metadata.drop_all(bind=engine)


def test_shutdown_ok_when_enabled(monkeypatch):
    monkeypatch.setattr(settings, "ENABLE_STACK_SHUTDOWN", True)
    monkeypatch.setattr(settings, "STACK_SHUTDOWN_COMMAND", "true")
    monkeypatch.setattr(settings, "STACK_SHUTDOWN_CWD", "")
    monkeypatch.setattr("app.api.system.time.sleep", lambda _: None)
    ran = []

    def fake_run(*_a, **_k):
        ran.append(1)

    monkeypatch.setattr("app.api.system.subprocess.run", fake_run)

    Base.metadata.create_all(bind=engine)
    try:
        with TestClient(app) as client:
            r = client.post("/api/system/shutdown", json={"confirm": True})
            assert r.status_code == 200
            assert r.json()["status"] == "scheduled"
        assert len(ran) == 1
    finally:
        monkeypatch.setattr(settings, "ENABLE_STACK_SHUTDOWN", False)
        monkeypatch.setattr(settings, "STACK_SHUTDOWN_COMMAND", "")
        Base.metadata.drop_all(bind=engine)
