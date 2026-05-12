"""Artifacts API - file upload/download."""

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.auth import require_auth
from app.config import settings
from app.database import get_db
from app.models.artifact import Artifact
from app.models.experiment import Experiment

router = APIRouter()

ARTIFACTS_ROOT = Path(settings.ARTIFACTS_DIR)


@router.get("")
def list_artifacts(
    experiment_id: int = Query(..., description="Experiment ID"),
    db: Session = Depends(get_db),
    _user_id: int = Depends(require_auth),
):
    exp = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")
    rows = (
        db.query(Artifact)
        .filter(Artifact.experiment_id == experiment_id)
        .order_by(Artifact.created_at.desc())
        .all()
    )
    return [
        {
            "id": a.id,
            "name": a.name,
            "artifact_type": a.artifact_type,
            "file_size": a.file_size,
            "experiment_id": a.experiment_id,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in rows
    ]


@router.get("/{artifact_id}/download")
def download_artifact(artifact_id: int, db: Session = Depends(get_db)):
    artifact = db.query(Artifact).filter(Artifact.id == artifact_id).first()
    if not artifact:
        raise HTTPException(status_code=404, detail="Artifact not found")

    path = ARTIFACTS_ROOT / artifact.file_path
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk")

    return FileResponse(path, filename=artifact.name)


@router.post("")
async def upload_artifact(
    experiment_id: int = Form(...),
    artifact_type: str = Form("file"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _user_id: int = Depends(require_auth),
):
    exp = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")

    ARTIFACTS_ROOT.mkdir(parents=True, exist_ok=True)
    exp_dir = ARTIFACTS_ROOT / f"exp_{experiment_id}"
    exp_dir.mkdir(exist_ok=True)

    ext = Path(file.filename or "bin").suffix
    unique_name = f"{uuid.uuid4().hex}{ext}"
    file_path = exp_dir / unique_name

    content = await file.read()
    file_path.write_bytes(content)

    rel_path = str(Path(f"exp_{experiment_id}") / unique_name)

    artifact = Artifact(
        experiment_id=experiment_id,
        name=file.filename or unique_name,
        artifact_type=artifact_type,
        file_path=rel_path,
        file_size=len(content),
    )
    db.add(artifact)
    db.commit()
    db.refresh(artifact)

    return {
        "id": artifact.id,
        "name": artifact.name,
        "artifact_type": artifact.artifact_type,
        "file_size": artifact.file_size,
    }
