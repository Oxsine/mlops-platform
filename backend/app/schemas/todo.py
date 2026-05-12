"""Todo schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class TodoBase(BaseModel):
    title: str = Field(..., max_length=500)
    description: Optional[str] = None
    deadline: Optional[datetime] = None
    completed: bool = False


class TodoCreate(TodoBase):
    project_id: int


class TodoUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=500)
    description: Optional[str] = None
    deadline: Optional[datetime] = None
    completed: Optional[bool] = None


class TodoResponse(TodoBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    user_id: Optional[int] = None
    vault_relpath: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    obsidian_open_url: Optional[str] = None


class SyncFromVaultResponse(BaseModel):
    updated: int
    created: int
    skipped: int
    errors: list[str] = []
