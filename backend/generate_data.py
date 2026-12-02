"""Fill the database with synthetic projects: python generate_data.py [count] [seed]
Run `alembic upgrade head` first. Skips projects that already exist."""
import sys

from sqlalchemy import select

from app import models  # noqa: F401
from app.database import SessionLocal
from app.models import Project
from app.synthetic import generate

count = int(sys.argv[1]) if len(sys.argv) > 1 else 500
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 23
with SessionLocal() as db:
    existing = set(db.execute(select(Project.name, Project.region, Project.planned_start)).all())
    new = [p for p in generate(count, seed) if (p["name"], p["region"], p["planned_start"]) not in existing]
    db.add_all(Project(**p) for p in new)
    db.commit()
print(f"added {len(new)} projects ({count - len(new)} already existed)")
