#!/usr/bin/env python3
"""Run seed manually: cd backend && python -m scripts.seed"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import Base, engine
from app.models import Experiment, Model, Project  # noqa: F401
from app.seed import seed_demo_data

if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    seed_demo_data()
