"""Model and ModelVersion models."""

from sqlalchemy import JSON, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


class Model(Base):
    """Registered ML model (logical entity)."""

    __tablename__ = "models"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    project = relationship("Project", back_populates="models")
    versions = relationship("ModelVersion", back_populates="model", cascade="all, delete-orphan")


class ModelVersion(Base):
    """Single version of a model (from experiment)."""

    __tablename__ = "model_versions"

    id = Column(Integer, primary_key=True, index=True)
    model_id = Column(Integer, ForeignKey("models.id"), nullable=False)
    version = Column(Integer, nullable=False)  # 1, 2, 3...
    experiment_id = Column(Integer, ForeignKey("experiments.id"), nullable=True)
    metrics = Column(JSON, nullable=True)  # {"accuracy": 0.95, "loss": 0.1}
    parameters = Column(JSON, nullable=True)
    artifact_id = Column(Integer, ForeignKey("artifacts.id"), nullable=True)
    stage = Column(String(32), default="development")  # development, staging, production, archived
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    model = relationship("Model", back_populates="versions")
