"""Experiment schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class ExperimentBase(BaseModel):
    name: str
    parameters: Optional[Dict[str, Any]] = None
    dataset_name: Optional[str] = None
    dataset_version: Optional[str] = None


class ExperimentCreate(ExperimentBase):
    project_id: int


class ExperimentUpdate(BaseModel):
    name: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None
    status: Optional[str] = None
    dataset_name: Optional[str] = None
    dataset_version: Optional[str] = None


class ExperimentCompareRequest(BaseModel):
    experiment_ids: list[int]


class ExperimentCompareRow(BaseModel):
    experiment_id: int
    name: str
    project_id: int
    status: str
    dataset_name: Optional[str] = None
    dataset_version: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None
    last_metrics: Dict[str, float]


class ExperimentCompareResponse(BaseModel):
    experiments: list[ExperimentCompareRow]
    metric_names: list[str]


class MetricLog(BaseModel):
    name: str
    value: float
    step: Optional[int] = None


class MetricResponse(BaseModel):
    name: str
    value: float
    step: Optional[int] = None

    class Config:
        from_attributes = True


class ExperimentResponse(BaseModel):
    id: int
    name: str
    project_id: int
    parameters: Optional[Dict[str, Any]] = None
    dataset_name: Optional[str] = None
    dataset_version: Optional[str] = None
    status: str
    metrics: Optional[List[MetricResponse]] = []
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True
