"""Projects API."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import require_auth
from app.database import get_db
from app.models.project import Project
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectUpdate
from app.services.audit import log_audit
from app.services.obsidian_vault import delete_project_todos_dir

router = APIRouter()


@router.get("", response_model=list[ProjectResponse])
def list_projects(db: Session = Depends(get_db)):
    return db.query(Project).order_by(Project.created_at.desc()).all()


@router.post("", response_model=ProjectResponse)
def create_project(
    project: ProjectCreate,
    db: Session = Depends(get_db),
    user_id: int = Depends(require_auth),
):
    db_project = Project(**project.model_dump())
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    log_audit(
        db,
        user_id=user_id,
        action="create",
        entity_type="project",
        entity_id=db_project.id,
        details={"name": db_project.name},
    )
    db.commit()
    return db_project


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(project_id: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: int,
    project: ProjectUpdate,
    db: Session = Depends(get_db),
    user_id: int = Depends(require_auth),
):
    db_project = db.query(Project).filter(Project.id == project_id).first()
    if not db_project:
        raise HTTPException(status_code=404, detail="Project not found")
    for k, v in project.model_dump(exclude_unset=True).items():
        setattr(db_project, k, v)
    db.commit()
    db.refresh(db_project)
    log_audit(
        db,
        user_id=user_id,
        action="update",
        entity_type="project",
        entity_id=project_id,
        details=project.model_dump(exclude_unset=True),
    )
    db.commit()
    return db_project


@router.delete("/{project_id}")
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    user_id: int = Depends(require_auth),
):
    db_project = db.query(Project).filter(Project.id == project_id).first()
    if not db_project:
        raise HTTPException(status_code=404, detail="Project not found")
    log_audit(
        db,
        user_id=user_id,
        action="delete",
        entity_type="project",
        entity_id=project_id,
        details={"name": db_project.name},
    )
    db.delete(db_project)
    db.commit()
    delete_project_todos_dir(project_id)
    return {"ok": True}
