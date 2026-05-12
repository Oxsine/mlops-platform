#!/usr/bin/env python3
"""
Показательный проект — создаёт один простой ML-проект с экспериментами и моделью.
Запуск: make demo-project

Требуется заголовок X-API-Key (по умолчанию SECRET_KEY из окружения, как в backend).
"""

import os
from pathlib import Path

import httpx

API = os.environ.get("MLOPS_API", "http://127.0.0.1:8000/api")
SCRIPT_DIR = Path(__file__).resolve().parent
SAMPLES_DIR = SCRIPT_DIR.parent / "data" / "samples"


def _auth_headers():
    key = os.environ.get("SECRET_KEY", "your-secret-key-change-in-production")
    return {"X-API-Key": key}


def _upload_sample_artifact(
    client: httpx.Client, headers: dict, exp_id: int, filename: str, artifact_type: str
):
    path = SAMPLES_DIR / filename
    if not path.is_file():
        return
    r = client.post(
        f"{API}/artifacts",
        data={"experiment_id": str(exp_id), "artifact_type": artifact_type},
        files={"file": (path.name, path.read_bytes())},
        headers=headers,
    )
    r.raise_for_status()
    print(f"  ✓ Артефакт: {filename} ({artifact_type})")


def main():
    headers = _auth_headers()
    with httpx.Client(timeout=30.0) as client:
        r = client.post(
            f"{API}/projects",
            json={
                "name": "Первый ML-проект",
                "description": "Простой пример: предсказание цены дома по площади. Показывает полный цикл: эксперименты → метрики → модель.",
                "tags": "demo, regression, sklearn",
            },
            headers=headers,
        )
        r.raise_for_status()
        project = r.json()
        project_id = project["id"]
        print(f"✓ Проект создан: {project['name']} (id={project_id})")

        experiments = []
        for name, lr, status in [
            ("lr-0.01", 0.01, "completed"),
            ("lr-0.001", 0.001, "completed"),
            ("lr-0.0001", 0.0001, "failed"),
        ]:
            r = client.post(
                f"{API}/experiments",
                json={
                    "project_id": project_id,
                    "name": name,
                    "parameters": {"lr": lr, "epochs": 100},
                },
                headers=headers,
            )
            r.raise_for_status()
            exp = r.json()
            experiments.append(exp)
            exp_id = exp["id"]

            for step in range(1, 11):
                loss = 1.0 / (step * lr * 100)
                mae = 0.5 - step * 0.04
                client.post(
                    f"{API}/experiments/{exp_id}/metrics",
                    json=[
                        {"name": "loss", "value": loss, "step": step},
                        {"name": "mae", "value": max(0.05, mae), "step": step},
                    ],
                    headers=headers,
                ).raise_for_status()

            client.put(
                f"{API}/experiments/{exp_id}",
                json={"status": status},
                headers=headers,
            ).raise_for_status()
            print(f"  ✓ Эксперимент: {name} ({status})")

        best_exp = experiments[0]
        _upload_sample_artifact(client, headers, best_exp["id"], "housing_toy.csv", "dataset")
        _upload_sample_artifact(client, headers, best_exp["id"], "training.log", "log")

        r = client.post(
            f"{API}/models",
            json={
                "project_id": project_id,
                "name": "house-price-model",
                "description": "Линейная регрессия для предсказания цены дома",
            },
            headers=headers,
        )
        r.raise_for_status()
        model = r.json()

        r = client.post(
            f"{API}/models/{model['id']}/versions",
            json={
                "experiment_id": best_exp["id"],
                "metrics": {"mae": 0.12, "loss": 0.02},
                "parameters": {"lr": 0.01, "epochs": 100},
            },
            headers=headers,
        )
        r.raise_for_status()
        print(f"✓ Модель зарегистрирована: {model['name']} v1")

    print(f"\nГотово! Откройте http://localhost:5173 и выберите проект «{project['name']}»")


if __name__ == "__main__":
    main()
