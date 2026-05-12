#!/usr/bin/env python3
"""Полное демо: один пользователь и пять проектов (эксперименты, метрики, модели, версии, артефакты, аудит).

Запуск из каталога backend:
  DATABASE_URL=postgresql://mlops:mlops@127.0.0.1:5433/mlops PYTHONPATH=. python -m scripts.seed_full_demo

В Docker (backend должен видеть ту же БД):
  docker compose exec backend python -m scripts.seed_full_demo

Вход: username ``demouser``, password ``demo12345``, email ``demo@mlops.local``.

Внимание: все текущие данные в таблицах приложения удаляются перед заполнением.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy.orm import Session

# Bcrypt-хеш пароля demo12345 (совместим с passlib в app.auth; без вызова hash при импорте).
_DEMO_PASSWORD_HASH = "$2b$12$SDUwwMzEeAjRaBG0Utf7C.4kR86Jf22IhstQgRqr7QEj1ec9fwny."
from app.database import Base, SessionLocal, engine
from app.models import (
    Artifact,
    AuditEvent,
    Experiment,
    ExperimentMetric,
    Model,
    ModelVersion,
    Project,
    User,
)
from app.schema_migrate import ensure_schema
from app.seed import _attach_demo_sample_artifacts
from app.services.audit import log_audit


def _try_attach_samples(db: Session, experiment_id: int) -> None:
    """Копирует файлы из data/samples в ARTIFACTS_DIR; при ошибке диска не прерывает сид."""
    try:
        _attach_demo_sample_artifacts(db, experiment_id)
    except OSError as exc:
        print(f"Предупреждение: артефакты для experiment_id={experiment_id} пропущены ({exc})")


def _wipe(db: Session) -> None:
    """Удалить все строки в порядке, совместимом с внешними ключами (PostgreSQL и SQLite)."""
    db.query(AuditEvent).delete(synchronize_session=False)
    db.query(ModelVersion).delete(synchronize_session=False)
    db.query(ExperimentMetric).delete(synchronize_session=False)
    db.query(Artifact).delete(synchronize_session=False)
    db.query(Experiment).delete(synchronize_session=False)
    db.query(Model).delete(synchronize_session=False)
    db.query(Project).delete(synchronize_session=False)
    db.query(User).delete(synchronize_session=False)
    db.commit()


def _loss_acc_metrics(db: Session, experiment_id: int, steps: int = 12) -> None:
    for step in range(1, steps + 1):
        db.add(
            ExperimentMetric(
                experiment_id=experiment_id,
                name="loss",
                value=1.0 / step + 0.08 * (steps - step) / steps,
                step=step,
            )
        )
        db.add(
            ExperimentMetric(
                experiment_id=experiment_id,
                name="accuracy",
                value=min(0.96, 0.52 + step * 0.038),
                step=step,
            )
        )


def _f1_loss_metrics(db: Session, experiment_id: int, steps: int = 6, offset: float = 0.0) -> None:
    for step in range(1, steps + 1):
        db.add(
            ExperimentMetric(
                experiment_id=experiment_id,
                name="val_f1",
                value=min(0.93, 0.68 + step * 0.035 + offset),
                step=step,
            )
        )
        db.add(
            ExperimentMetric(
                experiment_id=experiment_id,
                name="val_loss",
                value=max(0.12, 0.55 - step * 0.065),
                step=step,
            )
        )


def _mae_rmse_metrics(db: Session, experiment_id: int, steps: int = 10) -> None:
    for step in range(1, steps + 1):
        db.add(
            ExperimentMetric(
                experiment_id=experiment_id,
                name="mae",
                value=max(0.08, 0.45 - step * 0.035),
                step=step,
            )
        )
        db.add(
            ExperimentMetric(
                experiment_id=experiment_id,
                name="rmse",
                value=max(0.11, 0.62 - step * 0.048),
                step=step,
            )
        )


def _ts_metrics(db: Session, experiment_id: int, steps: int = 8) -> None:
    for step in range(1, steps + 1):
        db.add(
            ExperimentMetric(
                experiment_id=experiment_id,
                name="smape",
                value=max(4.5, 18.0 - step * 1.6),
                step=step,
            )
        )
        db.add(
            ExperimentMetric(
                experiment_id=experiment_id,
                name="mape",
                value=max(3.2, 14.0 - step * 1.25),
                step=step,
            )
        )


def _rec_metrics(db: Session, experiment_id: int, steps: int = 5) -> None:
    for step in range(1, steps + 1):
        db.add(
            ExperimentMetric(
                experiment_id=experiment_id,
                name="ndcg@10",
                value=min(0.88, 0.42 + step * 0.085),
                step=step,
            )
        )
        db.add(
            ExperimentMetric(
                experiment_id=experiment_id,
                name="hit_rate@10",
                value=min(0.72, 0.28 + step * 0.078),
                step=step,
            )
        )


def _checkpoint_artifact_id(db: Session, experiment_id: int) -> int | None:
    row = (
        db.query(Artifact)
        .filter(
            Artifact.experiment_id == experiment_id,
            Artifact.artifact_type == "checkpoint",
        )
        .first()
    )
    return row.id if row else None


def _artifacts_dir_for_seed() -> Path:
    """Предпочитаем backend/artifacts; если нет прав — backend/artifacts_seed."""
    backend_root = Path(__file__).resolve().parent.parent
    primary = backend_root / "artifacts"
    try:
        primary.mkdir(parents=True, exist_ok=True)
        probe = primary / ".seed_write_test"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        return primary
    except OSError:
        fallback = backend_root / "artifacts_seed"
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    ensure_schema()

    from app.config import settings

    art_root = _artifacts_dir_for_seed()
    settings.ARTIFACTS_DIR = str(art_root)

    db = SessionLocal()
    try:
        _wipe(db)

        user = User(
            email="demo@mlops.local",
            username="demouser",
            hashed_password=_DEMO_PASSWORD_HASH,
        )
        db.add(user)
        db.flush()
        log_audit(
            db,
            user_id=user.id,
            action="create",
            entity_type="user",
            entity_id=user.id,
            details={"email": user.email, "username": user.username},
        )

        # --- Проект 1: CV ---
        p1 = Project(
            user_id=user.id,
            name="Классификация изображений (CIFAR-10)",
            description="Обучение ResNet / эффекты аугментаций и learning rate.",
            tags="cv, pytorch, cifar10, classification",
        )
        db.add(p1)
        db.flush()
        log_audit(
            db,
            user_id=user.id,
            action="create",
            entity_type="project",
            entity_id=p1.id,
            details={"name": p1.name},
        )

        exps1: list[Experiment] = []
        for name, lr, status, aug in [
            ("resnet18-baseline", 0.001, "completed", False),
            ("resnet18-lr-warmup", 0.0005, "completed", False),
            ("resnet34-deeper", 0.001, "completed", True),
            ("resnet18-strong-aug", 0.001, "running", True),
            ("efficientnet-b0-tune", 0.0002, "failed", False),
        ]:
            exp = Experiment(
                project_id=p1.id,
                name=name,
                parameters={"lr": lr, "batch_size": 128, "epochs": 40, "augment": aug},
                dataset_name="cifar10",
                dataset_version="v2024.1",
                status=status,
            )
            db.add(exp)
            db.flush()
            exps1.append(exp)
            _loss_acc_metrics(db, exp.id, steps=14)
            log_audit(
                db,
                user_id=user.id,
                action="create",
                entity_type="experiment",
                entity_id=exp.id,
                details={"name": name},
            )

        best_cv = exps1[2]
        _try_attach_samples(db, best_cv.id)

        m1 = Model(
            project_id=p1.id,
            name="cifar10-resnet",
            description="Основной классификатор CIFAR-10",
        )
        db.add(m1)
        db.flush()
        ck1 = _checkpoint_artifact_id(db, best_cv.id)
        db.add(
            ModelVersion(
                model_id=m1.id,
                version=1,
                experiment_id=exps1[0].id,
                metrics={"accuracy": 0.889, "loss": 0.42},
                parameters={"lr": 0.001, "arch": "resnet18"},
                artifact_id=None,
                stage="staging",
            )
        )
        db.add(
            ModelVersion(
                model_id=m1.id,
                version=2,
                experiment_id=best_cv.id,
                metrics={"accuracy": 0.923, "loss": 0.28},
                parameters={"lr": 0.001, "arch": "resnet34"},
                artifact_id=ck1,
                stage="production",
            )
        )
        log_audit(
            db,
            user_id=user.id,
            action="create",
            entity_type="model",
            entity_id=m1.id,
            details={"name": m1.name},
        )

        # --- Проект 2: NLP ---
        p2 = Project(
            user_id=user.id,
            name="Тональность текстов (RuBERT)",
            description="Fine-tuning трансформеров под русскоязычные отзывы.",
            tags="nlp, sentiment, transformers, rubert",
        )
        db.add(p2)
        db.flush()
        log_audit(
            db,
            user_id=user.id,
            action="create",
            entity_type="project",
            entity_id=p2.id,
            details={"name": p2.name},
        )

        exps2: list[Experiment] = []
        for i, (name, lr, status) in enumerate(
            [
                ("rubert-base-v1", 2e-5, "completed"),
                ("rubert-layer-freeze", 3e-5, "completed"),
                ("distilbert-contrast", 5e-5, "completed"),
                ("xlm-r-large-oom", 1e-5, "failed"),
            ]
        ):
            exp = Experiment(
                project_id=p2.id,
                name=name,
                parameters={"lr": lr, "max_length": 256, "epochs": 4, "fp16": True},
                dataset_name="ru_sentiment_reviews",
                dataset_version="hash:8f3a2c",
                status=status,
            )
            db.add(exp)
            db.flush()
            exps2.append(exp)
            _f1_loss_metrics(db, exp.id, steps=5, offset=0.01 * i)
            log_audit(
                db,
                user_id=user.id,
                action="create",
                entity_type="experiment",
                entity_id=exp.id,
                details={"name": name},
            )

        best_nlp = exps2[1]
        _try_attach_samples(db, best_nlp.id)

        m2 = Model(
            project_id=p2.id,
            name="sentiment-rubert",
            description="Бинарная тональность: негатив / позитив",
        )
        db.add(m2)
        db.flush()
        ck2 = _checkpoint_artifact_id(db, best_nlp.id)
        db.add(
            ModelVersion(
                model_id=m2.id,
                version=1,
                experiment_id=best_nlp.id,
                metrics={"val_f1": 0.901, "val_loss": 0.19},
                parameters={"lr": 3e-5, "backbone": "rubert-base"},
                artifact_id=ck2,
                stage="production",
            )
        )
        log_audit(
            db,
            user_id=user.id,
            action="create",
            entity_type="model",
            entity_id=m2.id,
            details={"name": m2.name},
        )

        # --- Проект 3: Регрессия ---
        p3 = Project(
            user_id=user.id,
            name="Прогноз цены жилья",
            description="Табличные признаки, линейные и ансамблевые модели.",
            tags="regression, sklearn, tabular",
        )
        db.add(p3)
        db.flush()
        log_audit(
            db,
            user_id=user.id,
            action="create",
            entity_type="project",
            entity_id=p3.id,
            details={"name": p3.name},
        )

        exps3: list[Experiment] = []
        for name, lr, status in [
            ("ridge-cv", 0.0, "completed"),
            ("gbrt-500-estimators", 0.05, "completed"),
            ("mlp-torch-small", 0.001, "failed"),
        ]:
            exp = Experiment(
                project_id=p3.id,
                name=name,
                parameters={"lr": lr, "features": 42, "train_rows": 12000},
                dataset_name="housing_ru_synth",
                dataset_version="v3",
                status=status,
            )
            db.add(exp)
            db.flush()
            exps3.append(exp)
            _mae_rmse_metrics(db, exp.id, steps=10)
            log_audit(
                db,
                user_id=user.id,
                action="create",
                entity_type="experiment",
                entity_id=exp.id,
                details={"name": name},
            )

        best_reg = exps3[1]
        _try_attach_samples(db, best_reg.id)

        m3 = Model(
            project_id=p3.id,
            name="house-price-gbrt",
            description="Gradient boosting для цены кв. м",
        )
        db.add(m3)
        db.flush()
        ck3 = _checkpoint_artifact_id(db, best_reg.id)
        db.add(
            ModelVersion(
                model_id=m3.id,
                version=1,
                experiment_id=best_reg.id,
                metrics={"mae": 0.11, "rmse": 0.15},
                parameters={"n_estimators": 500, "max_depth": 5},
                artifact_id=ck3,
                stage="production",
            )
        )
        db.add(
            ModelVersion(
                model_id=m3.id,
                version=2,
                experiment_id=exps3[0].id,
                metrics={"mae": 0.14, "rmse": 0.19},
                parameters={"alpha": 1.2},
                artifact_id=None,
                stage="archived",
            )
        )
        log_audit(
            db,
            user_id=user.id,
            action="create",
            entity_type="model",
            entity_id=m3.id,
            details={"name": m3.name},
        )

        # --- Проект 4: Временные ряды ---
        p4 = Project(
            user_id=user.id,
            name="Прогноз спроса (time series)",
            description="Многошаговый прогноз, сезонность, лаговые признаки.",
            tags="forecasting, lstm, retail",
        )
        db.add(p4)
        db.flush()
        log_audit(
            db,
            user_id=user.id,
            action="create",
            entity_type="project",
            entity_id=p4.id,
            details={"name": p4.name},
        )

        exps4: list[Experiment] = []
        for name, status in [
            ("seq2seq-lstm", "completed"),
            ("nbeats-weekly", "completed"),
            ("prophet-baseline", "running"),
        ]:
            exp = Experiment(
                project_id=p4.id,
                name=name,
                parameters={"horizon": 14, "history_len": 90},
                dataset_name="store_daily_units",
                dataset_version="2024-Q4",
                status=status,
            )
            db.add(exp)
            db.flush()
            exps4.append(exp)
            _ts_metrics(db, exp.id, steps=8)
            log_audit(
                db,
                user_id=user.id,
                action="create",
                entity_type="experiment",
                entity_id=exp.id,
                details={"name": name},
            )

        best_ts = exps4[1]
        _try_attach_samples(db, best_ts.id)

        m4 = Model(
            project_id=p4.id,
            name="demand-forecaster",
            description="N-BEATS для недельного горизонта",
        )
        db.add(m4)
        db.flush()
        ck4 = _checkpoint_artifact_id(db, best_ts.id)
        db.add(
            ModelVersion(
                model_id=m4.id,
                version=1,
                experiment_id=exps4[0].id,
                metrics={"smape": 9.2, "mape": 7.1},
                parameters={"hidden": 128},
                artifact_id=None,
                stage="development",
            )
        )
        db.add(
            ModelVersion(
                model_id=m4.id,
                version=2,
                experiment_id=best_ts.id,
                metrics={"smape": 6.8, "mape": 5.4},
                parameters={"stacks": 2},
                artifact_id=ck4,
                stage="staging",
            )
        )
        log_audit(
            db,
            user_id=user.id,
            action="create",
            entity_type="model",
            entity_id=m4.id,
            details={"name": m4.name},
        )

        # --- Проект 5: Рекомендации ---
        p5 = Project(
            user_id=user.id,
            name="Рекомендации товаров",
            description="Matrix factorization + негативное сэмплирование.",
            tags="recommendations, embedding, ranking",
        )
        db.add(p5)
        db.flush()
        log_audit(
            db,
            user_id=user.id,
            action="create",
            entity_type="project",
            entity_id=p5.id,
            details={"name": p5.name},
        )

        exps5: list[Experiment] = []
        for name, status in [
            ("bpr-mf-64d", "completed"),
            ("bpr-mf-128d-neg5", "completed"),
            ("two-tower-coldstart", "failed"),
        ]:
            exp = Experiment(
                project_id=p5.id,
                name=name,
                parameters={"embedding_dim": 64 if "64" in name else 128, "neg_samples": 5},
                dataset_name="ecom_interactions",
                dataset_version="snapshot-nov",
                status=status,
            )
            db.add(exp)
            db.flush()
            exps5.append(exp)
            _rec_metrics(db, exp.id, steps=6)
            log_audit(
                db,
                user_id=user.id,
                action="create",
                entity_type="experiment",
                entity_id=exp.id,
                details={"name": name},
            )

        best_rec = exps5[1]
        _try_attach_samples(db, best_rec.id)

        m5 = Model(
            project_id=p5.id,
            name="prod-reco-bpr",
            description="BPR + implicit feedback",
        )
        db.add(m5)
        db.flush()
        ck5 = _checkpoint_artifact_id(db, best_rec.id)
        db.add(
            ModelVersion(
                model_id=m5.id,
                version=1,
                experiment_id=best_rec.id,
                metrics={"ndcg@10": 0.854, "hit_rate@10": 0.61},
                parameters={"dim": 128, "neg": 5},
                artifact_id=ck5,
                stage="production",
            )
        )
        log_audit(
            db,
            user_id=user.id,
            action="create",
            entity_type="model",
            entity_id=m5.id,
            details={"name": m5.name},
        )

        log_audit(
            db,
            user_id=user.id,
            action="seed",
            entity_type="system",
            entity_id=None,
            details={"message": "seed_full_demo completed", "projects": 5},
        )

        db.commit()
        print(
            "Готово: 1 пользователь (demouser / demo12345), 5 проектов с экспериментами, метриками, моделями, версиями."
        )
        print("Артефакты: для «лучших» экспериментов (если есть backend/data/samples/).")
        if art_root.name == "artifacts_seed":
            print(
                f"Файлы артефактов записаны в {art_root} (./artifacts недоступен для записи). "
                "Укажите в .env / окружении backend: "
                f'ARTIFACTS_DIR="{art_root}"'
            )
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
