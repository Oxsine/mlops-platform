# Jupyter + MLOps Platform

## Запуск JupyterLab в Docker

```bash
docker-compose up -d jupyter
```

Откройте http://localhost:8888 — в консоли будет ссылка с токеном.

## Добавление существующего Jupyter-проекта

Импорт ноутбуков (.ipynb) в платформу как артефакты:

```bash
# Создать новый проект и загрузить ноутбуки
make import-jupyter path=./my_notebooks project_name="Мой проект"

# Добавить в существующий проект
make import-jupyter path=./experiment.ipynb project_id=1
```

Локально (backend должен быть запущен):

```bash
python jupyter/import_project.py ./notebooks/ --project-name "Мой проект"
python jupyter/import_project.py ./notebook.ipynb --project-id 1
```

## Использование

1. Откройте `notebooks/mlops_example.ipynb`
2. В ячейке с `MLOpsClient` укажите:
   - **В Docker**: `tracking_uri="http://backend:8000"`
   - **Локальный Jupyter**: `tracking_uri="http://localhost:8000"`
3. Создайте проект в UI (http://localhost:5173) и подставьте его `id` в `project_id`

## Локальный Jupyter (без Docker)

```bash
pip install -e sdk/
pip install jupyterlab
jupyter lab
```

В ноутбуке используйте `tracking_uri="http://localhost:8000"` (backend должен быть запущен).
