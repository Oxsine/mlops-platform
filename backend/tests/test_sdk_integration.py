"""SDK integration tests - MLOpsClient against test API."""

import os
import sys

import pytest

os.environ["DATABASE_URL"] = "sqlite:///./test_sdk.db"
os.environ["DISABLE_AUTH"] = "1"

# Add sdk to path
sys.path.insert(0, str(os.path.join(os.path.dirname(__file__), "..", "..", "sdk")))

from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app


@pytest.fixture
def client():
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)


def test_sdk_flow_create_experiment_log_metrics(client: TestClient):
    """Same HTTP paths as MLOpsClient: experiment, metrics, status."""
    r = client.post("/api/projects", json={"name": "SDK Test", "description": ""})
    pid = r.json()["id"]

    r = client.post(
        "/api/experiments",
        json={"project_id": pid, "name": "sdk-exp", "parameters": {"lr": 0.001}},
    )
    assert r.status_code == 200
    exp_id = r.json()["id"]

    r = client.post(
        f"/api/experiments/{exp_id}/metrics",
        json=[
            {"name": "loss", "value": 0.5, "step": 1},
            {"name": "accuracy", "value": 0.9, "step": 1},
        ],
    )
    assert r.status_code == 200
    assert r.json()["logged"] == 2

    r = client.put(f"/api/experiments/{exp_id}", json={"status": "completed"})
    assert r.status_code == 200

    r = client.get(f"/api/experiments/{exp_id}/metrics")
    assert len(r.json()) == 2


def test_sdk_client_import():
    """Verify MLOpsClient can be imported and instantiated."""
    try:
        from mlops_client import MLOpsClient
    except ImportError:
        pytest.skip("mlops-client not installed (pip install -e ../sdk)")

    c = MLOpsClient(tracking_uri="http://localhost:8000", api_key="test")
    assert c.tracking_uri == "http://localhost:8000"
    assert "X-API-Key" in c._headers
