"""Tests for protected endpoints (401 without auth)."""

import os
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///./test_protected.db"

from app.config import settings
from app.database import Base, engine
from app.main import app


@pytest.fixture
def client():
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(autouse=True)
def auth_required():
    """Enable auth for all tests in this module."""
    with patch.object(settings, "DISABLE_AUTH", False):
        yield


@pytest.fixture
def auth_headers(client: TestClient):
    """Register and get token."""
    client.post(
        "/api/auth/register",
        json={"email": "auth@test.com", "username": "authtest", "password": "pass1234"},
    )
    r = client.post("/api/auth/login", json={"username": "authtest", "password": "pass1234"})
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_create_project_401_without_auth(client: TestClient):
    r = client.post("/api/projects", json={"name": "Test", "description": ""})
    assert r.status_code == 401


def test_create_project_200_with_token(client: TestClient, auth_headers):
    r = client.post(
        "/api/projects",
        json={"name": "Test", "description": ""},
        headers=auth_headers,
    )
    assert r.status_code == 200


def test_create_project_200_with_api_key(client: TestClient):
    r = client.post(
        "/api/projects",
        json={"name": "ApiKey", "description": ""},
        headers={"X-API-Key": settings.SECRET_KEY},
    )
    assert r.status_code == 200


def test_delete_project_401_without_auth(client: TestClient, auth_headers):
    r = client.post(
        "/api/projects",
        json={"name": "ToDel", "description": ""},
        headers=auth_headers,
    )
    pid = r.json()["id"]
    r2 = client.delete(f"/api/projects/{pid}")  # no auth
    assert r2.status_code == 401


def test_list_projects_public(client: TestClient):
    """GET endpoints are public."""
    r = client.get("/api/projects")
    assert r.status_code == 200


def test_list_todos_global_401_without_auth(client: TestClient):
    r = client.get("/api/todos")
    assert r.status_code == 401


def test_list_todos_global_200_with_token(client: TestClient, auth_headers):
    r = client.get("/api/todos", headers=auth_headers)
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_list_todos_by_project_public(client: TestClient):
    r = client.get("/api/todos?project_id=999999")
    assert r.status_code == 200
    assert r.json() == []
