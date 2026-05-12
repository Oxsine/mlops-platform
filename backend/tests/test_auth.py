"""Auth API tests."""

import os

import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///./test_auth.db"
os.environ["DISABLE_AUTH"] = "1"

from app.database import Base, engine
from app.main import app


@pytest.fixture
def client():
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)


def test_register(client: TestClient):
    r = client.post(
        "/api/auth/register",
        json={"email": "test@example.com", "username": "testuser", "password": "secret123"},
    )
    assert r.status_code == 200
    data = r.json()
    assert "access_token" in data
    assert data.get("token_type") == "bearer"


def test_register_without_email(client: TestClient):
    r = client.post(
        "/api/auth/register",
        json={"username": "onlyuser", "password": "secret123"},
    )
    assert r.status_code == 200
    assert "access_token" in r.json()


def test_register_duplicate_email(client: TestClient):
    client.post(
        "/api/auth/register",
        json={"email": "dup@example.com", "username": "user1", "password": "password1"},
    )
    r = client.post(
        "/api/auth/register",
        json={"email": "dup@example.com", "username": "user2", "password": "password1"},
    )
    assert r.status_code == 400
    assert "email" in r.json()["detail"].lower() or "already" in r.json()["detail"].lower()


def test_register_duplicate_username(client: TestClient):
    client.post(
        "/api/auth/register",
        json={"email": "a@x.com", "username": "same", "password": "password1"},
    )
    r = client.post(
        "/api/auth/register",
        json={"email": "b@x.com", "username": "same", "password": "password1"},
    )
    assert r.status_code == 400
    assert "username" in r.json()["detail"].lower() or "taken" in r.json()["detail"].lower()


def test_login_success(client: TestClient):
    client.post(
        "/api/auth/register",
        json={"email": "login@example.com", "username": "loguser", "password": "mypass1234"},
    )
    r = client.post(
        "/api/auth/login",
        json={"username": "loguser", "password": "mypass1234"},
    )
    assert r.status_code == 200
    assert "access_token" in r.json()


def test_login_wrong_password(client: TestClient):
    client.post(
        "/api/auth/register",
        json={"email": "w@x.com", "username": "wp", "password": "correct12"},
    )
    r = client.post(
        "/api/auth/login",
        json={"username": "wp", "password": "wrongpass"},
    )
    assert r.status_code == 401


def test_login_nonexistent_user(client: TestClient):
    r = client.post(
        "/api/auth/login",
        json={"username": "nobody", "password": "any"},
    )
    assert r.status_code == 401


def test_register_validation(client: TestClient):
    r = client.post(
        "/api/auth/register",
        json={"username": "", "password": "short"},
    )
    assert r.status_code == 422
