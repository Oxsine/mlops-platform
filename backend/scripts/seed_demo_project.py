#!/usr/bin/env python3
"""Add a demo project to the database. Run: python -m scripts.seed_demo_project"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import Base, engine
from app.models import Experiment, Model, Project  # noqa: F401
from app.seed import seed_demo_project

if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    seed_demo_project()
