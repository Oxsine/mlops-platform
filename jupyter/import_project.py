#!/usr/bin/env python3
"""
Добавление существующего Jupyter-проекта в MLOps Platform.

Использование:
  python jupyter/import_project.py <путь> [--project-id ID] [--project-name NAME]
  make import-jupyter path=./my_notebooks

Примеры:
  python jupyter/import_project.py ./experiment.ipynb --project-name "Мой проект"
  python jupyter/import_project.py ./notebooks/ --project-id 1
"""

import argparse
import json
import os
import sys
from pathlib import Path

import httpx

API = os.environ.get("MLOPS_API", "http://127.0.0.1:8000/api")


def find_notebooks(path: Path) -> list[Path]:
    """Найти все .ipynb в пути (файл или папка)."""
    path = path.resolve()
    if path.is_file() and path.suffix == ".ipynb":
        return [path]
    if path.is_dir():
        return sorted(path.rglob("*.ipynb"))
    return []


def read_notebook_metadata(path: Path) -> dict:
    """Извлечь метаданные из первой ячейки markdown."""
    try:
        nb = json.loads(path.read_text(encoding="utf-8"))
        for cell in nb.get("cells", []):
            if cell.get("cell_type") == "markdown" and cell.get("source"):
                text = "".join(cell["source"]).strip()
                if text and len(text) > 10:
                    return {"description": text[:500]}
    except Exception:
        pass
    return {}


def main():
    parser = argparse.ArgumentParser(
        description="Добавить Jupyter-проект (ноутбуки) в MLOps Platform"
    )
    parser.add_argument(
        "path",
        type=Path,
        help="Путь к .ipynb файлу или папке с ноутбуками",
    )
    parser.add_argument(
        "--project-id",
        type=int,
        help="ID существующего проекта",
    )
    parser.add_argument(
        "--project-name",
        type=str,
        help="Название нового проекта (если project-id не указан)",
    )
    parser.add_argument(
        "--experiment-name",
        type=str,
        default="imported-notebooks",
        help="Название эксперимента для артефактов (по умолчанию: imported-notebooks)",
    )
    args = parser.parse_args()

    notebooks = find_notebooks(args.path)
    if not notebooks:
        print(f"Ошибка: не найдено .ipynb в {args.path}")
        sys.exit(1)

    print(f"Найдено ноутбуков: {len(notebooks)}")

    with httpx.Client(timeout=60.0) as client:
        # 1. Получить или создать проект
        if args.project_id:
            r = client.get(f"{API}/projects/{args.project_id}")
            r.raise_for_status()
            project = r.json()
            project_id = project["id"]
            print(f"Проект: {project['name']} (id={project_id})")
        elif args.project_name:
            r = client.post(
                f"{API}/projects",
                json={
                    "name": args.project_name,
                    "description": f"Импортировано из {args.path}",
                    "tags": "jupyter, imported",
                },
            )
            r.raise_for_status()
            project = r.json()
            project_id = project["id"]
            print(f"✓ Проект создан: {project['name']} (id={project_id})")
        else:
            print("Укажите --project-id или --project-name")
            sys.exit(1)

        # 2. Создать эксперимент для артефактов
        r = client.post(
            f"{API}/experiments",
            json={
                "project_id": project_id,
                "name": args.experiment_name,
                "parameters": {"source": "jupyter-import", "path": str(args.path)},
            },
        )
        r.raise_for_status()
        exp = r.json()
        exp_id = exp["id"]
        print(f"✓ Эксперимент создан: {exp['name']} (id={exp_id})")

        # 3. Загрузить ноутбуки как артефакты
        for nb_path in notebooks:
            with open(nb_path, "rb") as f:
                r = client.post(
                    f"{API}/artifacts",
                    data={
                        "experiment_id": exp_id,
                        "artifact_type": "notebook",
                    },
                    files={"file": (nb_path.name, f, "application/json")},
                )
                r.raise_for_status()
                art = r.json()
                print(f"  ✓ Загружен: {nb_path.name} (артефакт id={art['id']})")

        # 4. Завершить эксперимент
        client.put(f"{API}/experiments/{exp_id}", json={"status": "completed"}).raise_for_status()

    print(f"\nГотово! Откройте http://localhost:5173/projects/{project_id}")


if __name__ == "__main__":
    main()
