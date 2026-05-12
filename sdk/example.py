#!/usr/bin/env python3
"""Example: logging experiment to MLOps Platform."""

from mlops_client import MLOpsClient

client = MLOpsClient(tracking_uri="http://localhost:8000")

# Create project first via API or UI, then use its ID
project_id = 1

# Create experiment
exp_id = client.create_experiment(
    project_id=project_id,
    name="example-exp",
    parameters={"lr": 0.001, "batch_size": 32, "epochs": 10},
)

# Log metrics (simulated training loop)
for step in range(1, 11):
    loss = 1.0 / step
    accuracy = min(0.95, 0.5 + step * 0.05)
    client.log_metrics(exp_id, {"loss": loss, "accuracy": accuracy}, step=step)

# Mark as completed
client.set_experiment_status(exp_id, "completed")

print(f"Experiment {exp_id} logged successfully. View at http://localhost:5173")
