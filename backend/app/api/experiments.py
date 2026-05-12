"""Experiments API."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, selectinload

from app.auth import require_auth
from app.database import get_db
from app.models.experiment import Experiment, ExperimentMetric
from app.models.project import Project
from app.schemas.experiment import (
    ExperimentCompareRequest,
    ExperimentCompareResponse,
    ExperimentCompareRow,
    ExperimentCreate,
    ExperimentResponse,
    ExperimentUpdate,
    MetricLog,
    MetricResponse,
)
from app.services.audit import log_audit

router = APIRouter()


def _last_metrics_snapshot(db: Session, experiment_id: int) -> dict[str, float]:
    """Latest value per metric name (max step wins)."""
    rows = db.query(ExperimentMetric).filter(ExperimentMetric.experiment_id == experiment_id).all()
    best: dict[str, tuple[int, float]] = {}
    for m in rows:
        step = m.step if m.step is not None else -1
        if m.name not in best or step > best[m.name][0]:
            best[m.name] = (step, m.value)
    return {k: v[1] for k, v in best.items()}


@router.post("/compare", response_model=ExperimentCompareResponse)
def compare_experiments(
    body: ExperimentCompareRequest,
    db: Session = Depends(get_db),
):
    if len(body.experiment_ids) < 2:
        raise HTTPException(status_code=400, detail="Нужно минимум 2 эксперимента")
    exps = db.query(Experiment).filter(Experiment.id.in_(body.experiment_ids)).all()
    if len(exps) != len(set(body.experiment_ids)):
        raise HTTPException(status_code=404, detail="Один из экспериментов не найден")
    pids = {e.project_id for e in exps}
    if len(pids) != 1:
        raise HTTPException(
            status_code=400, detail="Все эксперименты должны быть из одного проекта"
        )
    rows: list[ExperimentCompareRow] = []
    all_names: set[str] = set()
    for e in exps:
        lm = _last_metrics_snapshot(db, e.id)
        all_names |= set(lm.keys())
        rows.append(
            ExperimentCompareRow(
                experiment_id=e.id,
                name=e.name,
                project_id=e.project_id,
                status=e.status,
                dataset_name=e.dataset_name,
                dataset_version=e.dataset_version,
                parameters=e.parameters,
                last_metrics=lm,
            )
        )
    return ExperimentCompareResponse(
        experiments=rows,
        metric_names=sorted(all_names),
    )


@router.get("", response_model=list[ExperimentResponse])
def list_experiments(
    project_id: int = Query(..., description="Project ID"),
    include_metrics: bool = Query(False, description="Include metrics (slower)"),
    db: Session = Depends(get_db),
):
    q = (
        db.query(Experiment)
        .filter(Experiment.project_id == project_id)
        .order_by(Experiment.created_at.desc())
    )
    if include_metrics:
        q = q.options(selectinload(Experiment.metrics))
    experiments = q.all()
    if not include_metrics:
        return [
            ExperimentResponse(
                id=e.id,
                name=e.name,
                project_id=e.project_id,
                parameters=e.parameters,
                dataset_name=e.dataset_name,
                dataset_version=e.dataset_version,
                status=e.status,
                created_at=e.created_at,
                metrics=[],
            )
            for e in experiments
        ]
    return experiments


@router.post("", response_model=ExperimentResponse)
def create_experiment(
    exp: ExperimentCreate,
    db: Session = Depends(get_db),
    user_id: int = Depends(require_auth),
):
    project = db.query(Project).filter(Project.id == exp.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    db_exp = Experiment(**exp.model_dump())
    db.add(db_exp)
    db.commit()
    db.refresh(db_exp)
    log_audit(
        db,
        user_id=user_id,
        action="create",
        entity_type="experiment",
        entity_id=db_exp.id,
        details={"name": db_exp.name, "project_id": db_exp.project_id},
    )
    db.commit()
    return db_exp


@router.get("/{experiment_id}", response_model=ExperimentResponse)
def get_experiment(experiment_id: int, db: Session = Depends(get_db)):
    exp = (
        db.query(Experiment)
        .options(selectinload(Experiment.metrics))
        .filter(Experiment.id == experiment_id)
        .first()
    )
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return exp


@router.put("/{experiment_id}", response_model=ExperimentResponse)
def update_experiment(
    experiment_id: int,
    exp: ExperimentUpdate,
    db: Session = Depends(get_db),
    user_id: int = Depends(require_auth),
):
    db_exp = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if not db_exp:
        raise HTTPException(status_code=404, detail="Experiment not found")
    for k, v in exp.model_dump(exclude_unset=True).items():
        setattr(db_exp, k, v)
    db.commit()
    db.refresh(db_exp)
    log_audit(
        db,
        user_id=user_id,
        action="update",
        entity_type="experiment",
        entity_id=experiment_id,
        details=exp.model_dump(exclude_unset=True),
    )
    db.commit()
    return db_exp


@router.post("/{experiment_id}/metrics")
def log_metrics(
    experiment_id: int,
    metrics: list[MetricLog],
    db: Session = Depends(get_db),
    user_id: int = Depends(require_auth),
):
    db_exp = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if not db_exp:
        raise HTTPException(status_code=404, detail="Experiment not found")

    for m in metrics:
        db_metric = ExperimentMetric(
            experiment_id=experiment_id,
            name=m.name,
            value=m.value,
            step=m.step,
        )
        db.add(db_metric)
    db.commit()
    log_audit(
        db,
        user_id=user_id,
        action="log_metrics",
        entity_type="experiment",
        entity_id=experiment_id,
        details={"count": len(metrics), "names": [x.name for x in metrics][:20]},
    )
    db.commit()
    return {"logged": len(metrics)}


@router.get("/{experiment_id}/metrics", response_model=list[MetricResponse])
def get_metrics(experiment_id: int, db: Session = Depends(get_db)):
    metrics = (
        db.query(ExperimentMetric)
        .filter(ExperimentMetric.experiment_id == experiment_id)
        .order_by(ExperimentMetric.step, ExperimentMetric.created_at)
        .all()
    )
    return metrics


@router.delete("/{experiment_id}")
def delete_experiment(
    experiment_id: int,
    db: Session = Depends(get_db),
    user_id: int = Depends(require_auth),
):
    db_exp = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if not db_exp:
        raise HTTPException(status_code=404, detail="Experiment not found")
    log_audit(
        db,
        user_id=user_id,
        action="delete",
        entity_type="experiment",
        entity_id=experiment_id,
        details={"name": db_exp.name},
    )
    db.delete(db_exp)
    db.commit()
    return {"ok": True}
