"""Artifact schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class ArtifactResponse(BaseModel):
    id: int
    experiment_id: int
    name: str
    artifact_type: Optional[str] = None
    file_size: Optional[int] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True
