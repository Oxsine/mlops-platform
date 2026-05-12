"""API tests."""

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_FIXTURES = Path(__file__).resolve().parent / "fixtures"

os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["DISABLE_AUTH"] = "1"


@pytest.fixture
def artifacts_dir(tmp_path, monkeypatch):
    """Store uploaded artifacts in a temp dir for isolation."""
    monkeypatch.setattr("app.api.artifacts.ARTIFACTS_ROOT", tmp_path)
    return tmp_path


# === Root & Health ===


def test_root(client: TestClient):
    r = client.get("/")
    assert r.status_code == 200
    assert "MLOps" in r.json()["message"]


# === Projects ===


def test_list_projects_empty(client: TestClient):
    r = client.get("/api/projects")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_create_and_get_project(client: TestClient):
    r = client.post("/api/projects", json={"name": "Test", "description": "Desc"})
    assert r.status_code == 200
    data = r.json()
    assert data["name"] == "Test"
    assert data["description"] == "Desc"
    pid = data["id"]

    r2 = client.get(f"/api/projects/{pid}")
    assert r2.status_code == 200
    assert r2.json()["name"] == "Test"


def test_update_project(client: TestClient):
    r = client.post("/api/projects", json={"name": "Orig", "description": "Old"})
    pid = r.json()["id"]
    r2 = client.put(f"/api/projects/{pid}", json={"name": "Updated", "description": "New"})
    assert r2.status_code == 200
    assert r2.json()["name"] == "Updated"
    assert r2.json()["description"] == "New"


def test_delete_project(client: TestClient):
    r = client.post("/api/projects", json={"name": "ToDelete", "description": ""})
    pid = r.json()["id"]
    r2 = client.delete(f"/api/projects/{pid}")
    assert r2.status_code == 200
    r3 = client.get(f"/api/projects/{pid}")
    assert r3.status_code == 404


def test_get_project_404(client: TestClient):
    r = client.get("/api/projects/99999")
    assert r.status_code == 404


# === Experiments ===


def test_create_experiment(client: TestClient):
    r = client.post("/api/projects", json={"name": "P", "description": ""})
    pid = r.json()["id"]
    r2 = client.post("/api/experiments", json={"project_id": pid, "name": "exp1"})
    assert r2.status_code == 200
    assert r2.json()["name"] == "exp1"


def test_create_experiment_with_params(client: TestClient):
    r = client.post("/api/projects", json={"name": "P2", "description": ""})
    pid = r.json()["id"]
    r2 = client.post(
        "/api/experiments",
        json={"project_id": pid, "name": "exp2", "parameters": {"lr": 0.001, "batch": 32}},
    )
    assert r2.status_code == 200
    assert r2.json()["parameters"] == {"lr": 0.001, "batch": 32}


def test_list_experiments(client: TestClient):
    r = client.post("/api/projects", json={"name": "P", "description": ""})
    pid = r.json()["id"]
    client.post("/api/experiments", json={"project_id": pid, "name": "e1"})
    client.post("/api/experiments", json={"project_id": pid, "name": "e2"})
    r2 = client.get(f"/api/experiments?project_id={pid}")
    assert r2.status_code == 200
    assert len(r2.json()) == 2


def test_log_metrics(client: TestClient):
    r = client.post("/api/projects", json={"name": "P", "description": ""})
    pid = r.json()["id"]
    r2 = client.post("/api/experiments", json={"project_id": pid, "name": "exp"})
    exp_id = r2.json()["id"]
    r3 = client.post(
        f"/api/experiments/{exp_id}/metrics",
        json=[
            {"name": "loss", "value": 0.5, "step": 1},
            {"name": "accuracy", "value": 0.9, "step": 1},
        ],
    )
    assert r3.status_code == 200
    assert r3.json()["logged"] == 2
    r4 = client.get(f"/api/experiments/{exp_id}/metrics")
    assert len(r4.json()) == 2


def test_update_experiment_status(client: TestClient):
    r = client.post("/api/projects", json={"name": "P", "description": ""})
    pid = r.json()["id"]
    r2 = client.post("/api/experiments", json={"project_id": pid, "name": "exp"})
    exp_id = r2.json()["id"]
    r3 = client.put(f"/api/experiments/{exp_id}", json={"status": "completed"})
    assert r3.status_code == 200
    assert r3.json()["status"] == "completed"


def test_delete_experiment(client: TestClient):
    r = client.post("/api/projects", json={"name": "P", "description": ""})
    pid = r.json()["id"]
    r2 = client.post("/api/experiments", json={"project_id": pid, "name": "exp"})
    exp_id = r2.json()["id"]
    r3 = client.delete(f"/api/experiments/{exp_id}")
    assert r3.status_code == 200
    r4 = client.get(f"/api/experiments/{exp_id}")
    assert r4.status_code == 404


def test_create_experiment_invalid_project(client: TestClient):
    r = client.post("/api/experiments", json={"project_id": 99999, "name": "exp"})
    assert r.status_code == 404


# === Models ===


def test_create_model(client: TestClient):
    r = client.post("/api/projects", json={"name": "P", "description": ""})
    pid = r.json()["id"]
    r2 = client.post(
        "/api/models", json={"project_id": pid, "name": "model1", "description": "Desc"}
    )
    assert r2.status_code == 200
    assert r2.json()["name"] == "model1"


def test_list_models(client: TestClient):
    r = client.post("/api/projects", json={"name": "P", "description": ""})
    pid = r.json()["id"]
    client.post("/api/models", json={"project_id": pid, "name": "m1"})
    client.post("/api/models", json={"project_id": pid, "name": "m2"})
    r2 = client.get(f"/api/models?project_id={pid}")
    assert r2.status_code == 200
    assert len(r2.json()) == 2


def test_create_model_version(client: TestClient):
    r = client.post("/api/projects", json={"name": "P", "description": ""})
    pid = r.json()["id"]
    r2 = client.post("/api/experiments", json={"project_id": pid, "name": "exp"})
    exp_id = r2.json()["id"]
    r3 = client.post("/api/models", json={"project_id": pid, "name": "model"})
    model_id = r3.json()["id"]
    r4 = client.post(
        f"/api/models/{model_id}/versions",
        json={"experiment_id": exp_id, "metrics": {"accuracy": 0.95}, "parameters": {"lr": 0.001}},
    )
    assert r4.status_code == 200
    assert r4.json()["version"] == 1


def test_list_model_versions(client: TestClient):
    r = client.post("/api/projects", json={"name": "P", "description": ""})
    pid = r.json()["id"]
    r2 = client.post("/api/models", json={"project_id": pid, "name": "model"})
    model_id = r2.json()["id"]
    client.post(f"/api/models/{model_id}/versions", json={"metrics": {}})
    client.post(f"/api/models/{model_id}/versions", json={"metrics": {}})
    r3 = client.get(f"/api/models/{model_id}/versions")
    assert r3.status_code == 200
    assert len(r3.json()) == 2


def test_delete_model(client: TestClient):
    r = client.post("/api/projects", json={"name": "P", "description": ""})
    pid = r.json()["id"]
    r2 = client.post("/api/models", json={"project_id": pid, "name": "model"})
    model_id = r2.json()["id"]
    r3 = client.delete(f"/api/models/{model_id}")
    assert r3.status_code == 200
    r4 = client.get(f"/api/models/{model_id}")
    assert r4.status_code == 404


def test_get_model_404(client: TestClient):
    r = client.get("/api/models/99999")
    assert r.status_code == 404


# === System ===


def test_system_stats(client: TestClient):
    r = client.get("/api/system/stats")
    assert r.status_code == 200
    data = r.json()
    assert "cpu_percent" in data
    assert "memory_percent" in data


def test_system_dashboard(client: TestClient):
    r = client.get("/api/system/dashboard")
    assert r.status_code == 200
    data = r.json()
    assert "projects" in data
    assert "experiments" in data
    assert "models" in data
    assert "audit_events" in data


def test_compare_experiments(client: TestClient):
    r = client.post("/api/projects", json={"name": "P", "description": ""})
    pid = r.json()["id"]
    e1 = client.post(
        "/api/experiments",
        json={
            "project_id": pid,
            "name": "a",
            "dataset_name": "ds",
            "dataset_version": "1.0",
        },
    ).json()["id"]
    e2 = client.post("/api/experiments", json={"project_id": pid, "name": "b"}).json()["id"]
    client.post(
        f"/api/experiments/{e1}/metrics",
        json=[{"name": "loss", "value": 0.1, "step": 1}],
    )
    client.post(
        f"/api/experiments/{e2}/metrics",
        json=[{"name": "loss", "value": 0.2, "step": 1}],
    )
    rc = client.post("/api/experiments/compare", json={"experiment_ids": [e1, e2]})
    assert rc.status_code == 200
    body = rc.json()
    assert len(body["experiments"]) == 2
    assert "loss" in body["metric_names"]
    assert body["experiments"][0]["dataset_name"] == "ds"


def test_model_version_stage(client: TestClient):
    r = client.post("/api/projects", json={"name": "P", "description": ""})
    pid = r.json()["id"]
    mid = client.post("/api/models", json={"project_id": pid, "name": "m"}).json()["id"]
    vid = client.post(
        f"/api/models/{mid}/versions", json={"metrics": {}, "stage": "staging"}
    ).json()["id"]
    assert client.get(f"/api/models/{mid}/versions").json()[0]["stage"] == "staging"
    r2 = client.patch(f"/api/models/{mid}/versions/{vid}", json={"stage": "production"})
    assert r2.status_code == 200
    assert r2.json()["stage"] == "production"


def test_audit_events_list(client: TestClient):
    client.post("/api/projects", json={"name": "Aud", "description": ""})
    ra = client.get("/api/audit/events?limit=10")
    assert ra.status_code == 200
    assert isinstance(ra.json(), list)


# === Validation ===


def test_create_project_validation(client: TestClient):
    r = client.post("/api/projects", json={})
    assert r.status_code == 422


def test_list_experiments_missing_project_id(client: TestClient):
    r = client.get("/api/experiments")
    assert r.status_code == 422


# === Artifacts ===


def _project_and_experiment(client: TestClient):
    r = client.post("/api/projects", json={"name": "ArtP", "description": ""})
    pid = r.json()["id"]
    r2 = client.post("/api/experiments", json={"project_id": pid, "name": "art_exp"})
    return pid, r2.json()["id"]


def test_upload_artifact(client: TestClient, artifacts_dir):
    _, exp_id = _project_and_experiment(client)
    r = client.post(
        "/api/artifacts",
        data={"experiment_id": str(exp_id), "artifact_type": "checkpoint"},
        files={"file": ("weights.bin", b"\x00\x01\x02", "application/octet-stream")},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["name"] == "weights.bin"
    assert body["artifact_type"] == "checkpoint"
    assert body["file_size"] == 3
    assert "id" in body


def test_upload_artifact_from_fixture_file(client: TestClient, artifacts_dir):
    _, exp_id = _project_and_experiment(client)
    raw = (_FIXTURES / "upload_me.txt").read_bytes()
    r = client.post(
        "/api/artifacts",
        data={"experiment_id": str(exp_id), "artifact_type": "file"},
        files={"file": ("upload_me.txt", raw, "text/plain")},
    )
    assert r.status_code == 200
    assert r.json()["name"] == "upload_me.txt"
    assert r.json()["file_size"] == len(raw)


def test_upload_artifact_experiment_not_found(client: TestClient, artifacts_dir):
    r = client.post(
        "/api/artifacts",
        data={"experiment_id": "99999", "artifact_type": "file"},
        files={"file": ("x.txt", b"hi", "text/plain")},
    )
    assert r.status_code == 404


def test_list_artifacts(client: TestClient, artifacts_dir):
    _, exp_id = _project_and_experiment(client)
    client.post(
        "/api/artifacts",
        data={"experiment_id": str(exp_id)},
        files={"file": ("a.txt", b"one", "text/plain")},
    )
    client.post(
        "/api/artifacts",
        data={"experiment_id": str(exp_id)},
        files={"file": ("b.txt", b"two", "text/plain")},
    )
    r = client.get(f"/api/artifacts?experiment_id={exp_id}")
    assert r.status_code == 200
    items = r.json()
    assert len(items) == 2
    names = {x["name"] for x in items}
    assert names == {"a.txt", "b.txt"}
    for x in items:
        assert "id" in x and "artifact_type" in x and "file_size" in x
        assert x["experiment_id"] == exp_id


def test_list_artifacts_experiment_not_found(client: TestClient, artifacts_dir):
    r = client.get("/api/artifacts?experiment_id=99999")
    assert r.status_code == 404


def test_list_artifacts_missing_experiment_id(client: TestClient, artifacts_dir):
    r = client.get("/api/artifacts")
    assert r.status_code == 422


def test_download_artifact(client: TestClient, artifacts_dir):
    _, exp_id = _project_and_experiment(client)
    up = client.post(
        "/api/artifacts",
        data={"experiment_id": str(exp_id)},
        files={"file": ("report.txt", b"hello artifact", "text/plain")},
    )
    aid = up.json()["id"]
    r = client.get(f"/api/artifacts/{aid}/download")
    assert r.status_code == 200
    assert r.content == b"hello artifact"


def test_download_artifact_not_found(client: TestClient, artifacts_dir):
    r = client.get("/api/artifacts/99999/download")
    assert r.status_code == 404


def test_download_artifact_missing_on_disk(client: TestClient, artifacts_dir):
    _, exp_id = _project_and_experiment(client)
    up = client.post(
        "/api/artifacts",
        data={"experiment_id": str(exp_id)},
        files={"file": ("gone.bin", b"x", "application/octet-stream")},
    )
    aid = up.json()["id"]
    exp_folder = artifacts_dir / f"exp_{exp_id}"
    for p in exp_folder.iterdir():
        p.unlink()
    r = client.get(f"/api/artifacts/{aid}/download")
    assert r.status_code == 404
