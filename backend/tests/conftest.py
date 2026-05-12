"""Pytest fixtures - set test DB before imports."""

import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")
os.environ["DISABLE_AUTH"] = "1"

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app


@pytest.fixture
def client():
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)
