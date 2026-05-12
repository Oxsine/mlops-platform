"""Model schemas."""

from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel


class ModelBase(BaseModel):
    name: str
    description: Optional[str] = None


class ModelCreate(ModelBase):
    project_id: int


STAGE_VALUES = frozenset({"development", "staging", "production", "archived"})


class ModelVersionCreate(BaseModel):
    experiment_id: Optional[int] = None
    metrics: Optional[Dict[str, float]] = None
    parameters: Optional[Dict[str, Any]] = None
    artifact_id: Optional[int] = None
    stage: Optional[str] = None


class ModelVersionUpdate(BaseModel):
    stage: str


class ModelVersionResponse(BaseModel):
    id: int
    version: int
    experiment_id: Optional[int] = None
    metrics: Optional[Dict[str, float]] = None
    parameters: Optional[Dict[str, Any]] = None
    stage: Optional[str] = "development"
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ModelResponse(BaseModel):
    id: int
    name: str
    project_id: int
    description: Optional[str] = None
    versions: Optional[list] = []
    versions_count: Optional[int] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True
