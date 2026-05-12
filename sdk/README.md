# MLOps Client - Python SDK

Клиент для логирования экспериментов в MLOps Platform.

## Установка

```bash
pip install -e .
```

## Использование

```python
from mlops_client import MLOpsClient

client = MLOpsClient(tracking_uri="http://localhost:8000")

# Создать эксперимент
exp_id = client.create_experiment(
    project_id=1,
    name="exp-001",
    parameters={"lr": 0.001, "batch_size": 32},
)

# Логировать метрики
client.log_metrics(exp_id, {"loss": 0.5, "accuracy": 0.9}, step=1)
client.log_metrics(exp_id, {"loss": 0.3, "accuracy": 0.95}, step=2)

# Завершить эксперимент
client.set_experiment_status(exp_id, "completed")

# Загрузить артефакт
client.upload_artifact(exp_id, "model.pt", artifact_type="model")
```

### Context manager

```python
with client.active_experiment(1, "exp-002", {"lr": 0.01}) as exp_id:
    for epoch in range(10):
        loss = train_one_epoch()
        client.log_metric(exp_id, "loss", loss, step=epoch)
```
