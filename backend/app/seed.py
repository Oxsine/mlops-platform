"""Seed demo data for development and testing."""

import shutil
import uuid
from pathlib import Path

from app.config import settings
from app.database import SessionLocal
from app.models.artifact import Artifact
from app.models.experiment import Experiment, ExperimentMetric
from app.models.model import Model, ModelVersion
from app.models.project import Project

SAMPLES_DIR = Path(__file__).resolve().parent.parent / "data" / "samples"


def _attach_demo_sample_artifacts(db, experiment_id: int) -> None:
    """Copy files from data/samples into ARTIFACTS_DIR and create Artifact rows."""
    if not SAMPLES_DIR.is_dir():
        return
    specs = [
        ("training.log", "log", "training.log"),
        ("model_config.yaml", "config", "model_config.yaml"),
        ("metrics_export.csv", "metrics", "metrics_export.csv"),
        ("mini_checkpoint.pt.txt", "checkpoint", "demo_checkpoint.stub"),
    ]
    root = Path(settings.ARTIFACTS_DIR)
    exp_dir = root / f"exp_{experiment_id}"
    exp_dir.mkdir(parents=True, exist_ok=True)
    for src_name, artifact_type, stored_name in specs:
        src = SAMPLES_DIR / src_name
        if not src.is_file():
            continue
        ext = src.suffix or ".bin"
        unique = f"{uuid.uuid4().hex}{ext}"
        dest = exp_dir / unique
        shutil.copy2(src, dest)
        rel = str(Path(f"exp_{experiment_id}") / unique)
        db.add(
            Artifact(
                experiment_id=experiment_id,
                name=stored_name,
                artifact_type=artifact_type,
                file_path=rel,
                file_size=dest.stat().st_size,
            )
        )


def seed_demo_data():
    """Create demo projects, experiments and models if database is empty."""
    db = SessionLocal()
    try:
        if db.query(Project).first():
            return  # Already has data

        # Project 1: Image Classification
        p1 = Project(
            name="Image Classification",
            description="Классификация изображений CIFAR-10 с использованием ResNet",
            tags="cv, classification, pytorch",
        )
        db.add(p1)
        db.flush()

        # Experiments for Project 1
        for i, (name, lr, status) in enumerate(
            [
                ("resnet18-lr001", 0.001, "completed"),
                ("resnet18-lr0001", 0.0001, "completed"),
                ("resnet34-lr001", 0.001, "completed"),
                ("resnet18-augmented", 0.001, "running"),
            ]
        ):
            exp = Experiment(
                project_id=p1.id,
                name=name,
                parameters={"lr": lr, "batch_size": 64, "epochs": 20},
                status=status,
                dataset_name="cifar10" if i == 0 else None,
                dataset_version="v1" if i == 0 else None,
            )
            db.add(exp)
            db.flush()
            # Add metrics
            for step in range(1, 11):
                db.add(
                    ExperimentMetric(
                        experiment_id=exp.id,
                        name="loss",
                        value=1.0 / step + 0.1 * (10 - step) / 10,
                        step=step,
                    )
                )
                db.add(
                    ExperimentMetric(
                        experiment_id=exp.id,
                        name="accuracy",
                        value=min(0.95, 0.5 + step * 0.045),
                        step=step,
                    )
                )

        # Model for Project 1
        m1 = Model(
            project_id=p1.id,
            name="resnet-classifier",
            description="ResNet для классификации CIFAR-10",
        )
        db.add(m1)
        db.flush()
        exp1 = db.query(Experiment).filter(Experiment.project_id == p1.id).first()
        db.add(
            ModelVersion(
                model_id=m1.id,
                version=1,
                experiment_id=exp1.id if exp1 else None,
                metrics={"accuracy": 0.92, "loss": 0.25},
                parameters={"lr": 0.001, "batch_size": 64},
                stage="production",
            )
        )

        # Project 2: NLP Sentiment
        p2 = Project(
            name="Sentiment Analysis",
            description="Анализ тональности текстов на русском языке",
            tags="nlp, sentiment, transformers",
        )
        db.add(p2)
        db.flush()

        # Experiments for Project 2
        for i, (name, lr, status) in enumerate(
            [
                ("bert-base-finetune", 2e-5, "completed"),
                ("rubert-tiny", 3e-5, "completed"),
                ("distilbert-experiment", 5e-5, "failed"),
            ]
        ):
            exp = Experiment(
                project_id=p2.id,
                name=name,
                parameters={"lr": lr, "max_length": 512, "epochs": 3},
                status=status,
            )
            db.add(exp)
            db.flush()
            for step in range(1, 4):
                db.add(
                    ExperimentMetric(
                        experiment_id=exp.id,
                        name="val_f1",
                        value=0.7 + step * 0.08 + (i * 0.02),
                        step=step,
                    )
                )
                db.add(
                    ExperimentMetric(
                        experiment_id=exp.id,
                        name="val_loss",
                        value=0.8 - step * 0.2,
                        step=step,
                    )
                )

        # Model for Project 2
        m2 = Model(
            project_id=p2.id,
            name="sentiment-bert",
            description="BERT fine-tuned для sentiment analysis",
        )
        db.add(m2)
        db.flush()
        exp2 = db.query(Experiment).filter(Experiment.project_id == p2.id).first()
        db.add(
            ModelVersion(
                model_id=m2.id,
                version=1,
                experiment_id=exp2.id if exp2 else None,
                metrics={"val_f1": 0.89, "val_loss": 0.15},
                parameters={"lr": 2e-5},
            )
        )

        first_cv_exp = (
            db.query(Experiment)
            .filter(Experiment.project_id == p1.id)
            .order_by(Experiment.id.asc())
            .first()
        )
        if first_cv_exp:
            _attach_demo_sample_artifacts(db, first_cv_exp.id)

        db.commit()
        print(
            "Demo data seeded: 2 projects, experiments, models (+ sample artifacts if data/samples present)"
        )
    finally:
        db.close()


def seed_demo_project():
    """Add one demo project with experiments and model (can be run when DB already has data)."""
    db = SessionLocal()
    try:
        p = Project(
            name="Demo Project",
            description="Демонстрационный ML-проект для тестирования платформы",
            tags="demo, ml, tutorial",
        )
        db.add(p)
        db.flush()

        for i, (name, lr, status) in enumerate(
            [
                ("demo-exp-1", 0.01, "completed"),
                ("demo-exp-2", 0.001, "running"),
            ]
        ):
            exp = Experiment(
                project_id=p.id,
                name=name,
                parameters={"lr": lr, "batch_size": 32, "epochs": 10},
                status=status,
            )
            db.add(exp)
            db.flush()
            for step in range(1, 6):
                db.add(
                    ExperimentMetric(
                        experiment_id=exp.id,
                        name="loss",
                        value=1.0 / step + 0.05,
                        step=step,
                    )
                )
                db.add(
                    ExperimentMetric(
                        experiment_id=exp.id,
                        name="accuracy",
                        value=min(0.9, 0.4 + step * 0.1),
                        step=step,
                    )
                )

        m = Model(
            project_id=p.id,
            name="demo-model",
            description="Демо-модель для тестирования",
        )
        db.add(m)
        db.flush()
        exp_first = db.query(Experiment).filter(Experiment.project_id == p.id).first()
        db.add(
            ModelVersion(
                model_id=m.id,
                version=1,
                experiment_id=exp_first.id if exp_first else None,
                metrics={"accuracy": 0.85, "loss": 0.3},
                parameters={"lr": 0.01},
            )
        )

        if exp_first:
            _attach_demo_sample_artifacts(db, exp_first.id)

        db.commit()
        print(f"Demo project created: id={p.id}, name='{p.name}'")
        return p.id
    finally:
        db.close()
