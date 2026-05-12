"""MLOps Platform Python SDK - client for logging experiments."""

from typing import Any, Dict, List, Optional

import httpx


class MLOpsClient:
    """Client for logging experiments to MLOps Platform."""

    def __init__(
        self,
        tracking_uri: str = "http://localhost:8000",
        api_key: Optional[str] = None,
    ):
        self.tracking_uri = tracking_uri.rstrip("/")
        self.api_key = api_key
        self._headers = {}
        if api_key:
            self._headers["X-API-Key"] = api_key

    def create_experiment(
        self,
        project_id: int,
        name: str,
        parameters: Optional[Dict[str, Any]] = None,
        dataset_name: Optional[str] = None,
        dataset_version: Optional[str] = None,
    ) -> int:
        """Create experiment and return its ID."""
        payload: Dict[str, Any] = {
            "project_id": project_id,
            "name": name,
            "parameters": parameters or {},
        }
        if dataset_name is not None:
            payload["dataset_name"] = dataset_name
        if dataset_version is not None:
            payload["dataset_version"] = dataset_version
        with httpx.Client() as client:
            r = client.post(
                f"{self.tracking_uri}/api/experiments",
                json=payload,
                headers=self._headers,
            )
            r.raise_for_status()
            return r.json()["id"]

    def log_metrics(
        self,
        experiment_id: int,
        metrics: Dict[str, float],
        step: Optional[int] = None,
    ) -> None:
        """Log metrics for experiment."""
        payload = [{"name": k, "value": v, "step": step} for k, v in metrics.items()]
        with httpx.Client() as client:
            r = client.post(
                f"{self.tracking_uri}/api/experiments/{experiment_id}/metrics",
                json=payload,
                headers=self._headers,
            )
            r.raise_for_status()

    def log_metric(
        self,
        experiment_id: int,
        name: str,
        value: float,
        step: Optional[int] = None,
    ) -> None:
        """Log single metric."""
        self.log_metrics(experiment_id, {name: value}, step)

    def set_experiment_status(
        self,
        experiment_id: int,
        status: str = "completed",
    ) -> None:
        """Set experiment status (running, completed, failed)."""
        with httpx.Client() as client:
            r = client.put(
                f"{self.tracking_uri}/api/experiments/{experiment_id}",
                json={"status": status},
                headers=self._headers,
            )
            r.raise_for_status()

    def upload_artifact(
        self,
        experiment_id: int,
        path: str,
        artifact_type: str = "file",
    ) -> Dict:
        """Upload file as artifact."""
        with open(path, "rb") as f:
            with httpx.Client() as client:
                r = client.post(
                    f"{self.tracking_uri}/api/artifacts",
                    data={
                        "experiment_id": experiment_id,
                        "artifact_type": artifact_type,
                    },
                    files={"file": (path.split("/")[-1], f)},
                    headers=self._headers,
                )
                r.raise_for_status()
                return r.json()

    def compare_experiments(self, experiment_ids: List[int]) -> Dict[str, Any]:
        """Aggregate comparison: last metric values per experiment (same project)."""
        with httpx.Client() as client:
            r = client.post(
                f"{self.tracking_uri}/api/experiments/compare",
                json={"experiment_ids": experiment_ids},
                headers=self._headers,
            )
            r.raise_for_status()
            return r.json()

    def set_model_version_stage(
        self,
        model_id: int,
        version_id: int,
        stage: str,
    ) -> Dict[str, Any]:
        """Promote model version (development / staging / production / archived)."""
        with httpx.Client() as client:
            r = client.patch(
                f"{self.tracking_uri}/api/models/{model_id}/versions/{version_id}",
                json={"stage": stage},
                headers=self._headers,
            )
            r.raise_for_status()
            return r.json()

    def register_model_version(
        self,
        model_id: int,
        *,
        experiment_id: Optional[int] = None,
        metrics: Optional[Dict[str, float]] = None,
        parameters: Optional[Dict[str, Any]] = None,
        stage: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Register a new version for an existing model (Model Registry)."""
        payload: Dict[str, Any] = {}
        if experiment_id is not None:
            payload["experiment_id"] = experiment_id
        if metrics is not None:
            payload["metrics"] = metrics
        if parameters is not None:
            payload["parameters"] = parameters
        if stage is not None:
            payload["stage"] = stage
        with httpx.Client() as client:
            r = client.post(
                f"{self.tracking_uri}/api/models/{model_id}/versions",
                json=payload,
                headers=self._headers,
            )
            r.raise_for_status()
            return r.json()

    def active_experiment(
        self,
        project_id: int,
        name: str,
        parameters: Optional[Dict[str, Any]] = None,
    ):
        """Context manager for experiment lifecycle."""
        return _ActiveExperiment(self, project_id, name, parameters)


# Convenience context manager for experiment
class _ActiveExperiment:
    """Context manager for experiment lifecycle."""

    def __init__(
        self,
        client: MLOpsClient,
        project_id: int,
        name: str,
        parameters: Optional[Dict[str, Any]] = None,
    ):
        self.client = client
        self.project_id = project_id
        self.name = name
        self.parameters = parameters
        self.experiment_id: Optional[int] = None

    def __enter__(self) -> int:
        self.experiment_id = self.client.create_experiment(
            self.project_id, self.name, self.parameters
        )
        return self.experiment_id

    def __exit__(self, exc_type, exc_val, exc_tb):
        status = "failed" if exc_type else "completed"
        if self.experiment_id:
            self.client.set_experiment_status(self.experiment_id, status)
