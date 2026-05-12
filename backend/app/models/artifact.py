"""Artifact model."""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


class Artifact(Base):
    """File artifact (checkpoint, dataset, logs)."""

    __tablename__ = "artifacts"

    id = Column(Integer, primary_key=True, index=True)
    experiment_id = Column(Integer, ForeignKey("experiments.id"), nullable=False)
    name = Column(String(255), nullable=False)
    artifact_type = Column(String(50), nullable=True)  # model, checkpoint, dataset, log
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    experiment = relationship("Experiment", back_populates="artifacts")
