"""Models API (Model Registry)."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth import require_auth
from app.database import get_db
from app.models.model import Model, ModelVersion
from app.models.project import Project
from app.schemas.model import (
    STAGE_VALUES,
    ModelCreate,
    ModelResponse,
    ModelVersionCreate,
    ModelVersionResponse,
    ModelVersionUpdate,
)
from app.services.audit import log_audit

router = APIRouter()


@router.get("", response_model=list[ModelResponse])
def list_models(
    project_id: int = Query(..., description="Project ID"),
    db: Session = Depends(get_db),
):
    models = (
        db.query(Model)
        .filter(Model.project_id == project_id)
        .order_by(Model.created_at.desc())
        .all()
    )
    if not models:
        return []
    counts = (
        db.query(ModelVersion.model_id, func.count(ModelVersion.id).label("c"))
        .filter(ModelVersion.model_id.in_([m.id for m in models]))
        .group_by(ModelVersion.model_id)
        .all()
    )
    count_map = {mid: int(c) for mid, c in counts}
    return [
        ModelResponse(
            id=m.id,
            name=m.name,
            project_id=m.project_id,
            description=m.description,
            created_at=m.created_at,
            versions_count=count_map.get(m.id, 0),
        )
        for m in models
    ]


@router.post("", response_model=ModelResponse)
def create_model(
    model: ModelCreate,
    db: Session = Depends(get_db),
    user_id: int = Depends(require_auth),
):
    project = db.query(Project).filter(Project.id == model.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    db_model = Model(**model.model_dump())
    db.add(db_model)
    db.commit()
    db.refresh(db_model)
    log_audit(
        db,
        user_id=user_id,
        action="create",
        entity_type="model",
        entity_id=db_model.id,
        details={"name": db_model.name, "project_id": db_model.project_id},
    )
    db.commit()
    return db_model


@router.get("/{model_id}", response_model=ModelResponse)
def get_model(model_id: int, db: Session = Depends(get_db)):
    model = db.query(Model).filter(Model.id == model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")
    return model


@router.post("/{model_id}/versions", response_model=ModelVersionResponse)
def create_version(
    model_id: int,
    version_data: ModelVersionCreate,
    db: Session = Depends(get_db),
    user_id: int = Depends(require_auth),
):
    model = db.query(Model).filter(Model.id == model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")

    last_version = (
        db.query(ModelVersion)
        .filter(ModelVersion.model_id == model_id)
        .order_by(ModelVersion.version.desc())
        .first()
    )
    next_version = (last_version.version + 1) if last_version else 1

    stage = version_data.stage or "development"
    if stage not in STAGE_VALUES:
        raise HTTPException(status_code=400, detail=f"stage must be one of: {sorted(STAGE_VALUES)}")

    db_version = ModelVersion(
        model_id=model_id,
        version=next_version,
        experiment_id=version_data.experiment_id,
        metrics=version_data.metrics,
        parameters=version_data.parameters,
        artifact_id=version_data.artifact_id,
        stage=stage,
    )
    db.add(db_version)
    db.commit()
    db.refresh(db_version)
    log_audit(
        db,
        user_id=user_id,
        action="create",
        entity_type="model_version",
        entity_id=db_version.id,
        details={"model_id": model_id, "version": next_version, "stage": stage},
    )
    db.commit()
    return db_version


@router.patch("/{model_id}/versions/{version_id}", response_model=ModelVersionResponse)
def update_model_version_stage(
    model_id: int,
    version_id: int,
    body: ModelVersionUpdate,
    db: Session = Depends(get_db),
    user_id: int = Depends(require_auth),
):
    if body.stage not in STAGE_VALUES:
        raise HTTPException(status_code=400, detail=f"stage must be one of: {sorted(STAGE_VALUES)}")
    v = (
        db.query(ModelVersion)
        .filter(ModelVersion.id == version_id, ModelVersion.model_id == model_id)
        .first()
    )
    if not v:
        raise HTTPException(status_code=404, detail="Model version not found")
    old = v.stage
    v.stage = body.stage
    db.commit()
    db.refresh(v)
    log_audit(
        db,
        user_id=user_id,
        action="promote",
        entity_type="model_version",
        entity_id=version_id,
        details={"model_id": model_id, "from": old, "to": body.stage},
    )
    db.commit()
    return v


@router.get("/{model_id}/versions", response_model=list[ModelVersionResponse])
def list_versions(model_id: int, db: Session = Depends(get_db)):
    versions = (
        db.query(ModelVersion)
        .filter(ModelVersion.model_id == model_id)
        .order_by(ModelVersion.version.desc())
        .all()
    )
    return versions


@router.delete("/{model_id}")
def delete_model(
    model_id: int,
    db: Session = Depends(get_db),
    user_id: int = Depends(require_auth),
):
    db_model = db.query(Model).filter(Model.id == model_id).first()
    if not db_model:
        raise HTTPException(status_code=404, detail="Model not found")
    log_audit(
        db,
        user_id=user_id,
        action="delete",
        entity_type="model",
        entity_id=model_id,
        details={"name": db_model.name},
    )
    db.delete(db_model)
    db.commit()
    return {"ok": True}
