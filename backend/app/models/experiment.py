"""Experiment model."""

from sqlalchemy import JSON, Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


class Experiment(Base):
    """Single training run / experiment."""

    __tablename__ = "experiments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    parameters = Column(JSON, nullable=True)  # {"lr": 0.001, "batch_size": 32}
    dataset_name = Column(String(255), nullable=True)  # data lineage: logical dataset id
    dataset_version = Column(String(64), nullable=True)  # e.g. hash or semver
    status = Column(String(50), default="running")  # running, completed, failed
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    project = relationship("Project", back_populates="experiments")
    metrics = relationship(
        "ExperimentMetric", back_populates="experiment", cascade="all, delete-orphan"
    )
    artifacts = relationship("Artifact", back_populates="experiment", cascade="all, delete-orphan")


class ExperimentMetric(Base):
    """Metric logged for an experiment (supports step/epoch)."""

    __tablename__ = "experiment_metrics"

    id = Column(Integer, primary_key=True, index=True)
    experiment_id = Column(Integer, ForeignKey("experiments.id"), nullable=False)
    name = Column(String(100), nullable=False)
    value = Column(Float, nullable=False)
    step = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    experiment = relationship("Experiment", back_populates="metrics")
