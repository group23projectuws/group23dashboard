"""Score every unfinished (planned or active) project and store the predictions:
python score_projects.py   (run `python train_models.py` first). Re-running adds a newer prediction per project."""
from sqlalchemy import select

from app import models  # noqa: F401
from app.database import SessionLocal
from app.ml import model
from app.models import Prediction, Project
from app.risk import band_for

with SessionLocal() as db:
    todo = list(db.scalars(select(Project).where(Project.status.in_(["planned", "active"]))))
    for kind in ("delay", "cost"):
        for p, r in zip(todo, model.score(kind, todo)):
            db.add(Prediction(project_id=p.id, kind=kind, score=r["score"], band=band_for(r["score"]),
                              reasons=r["reasons"], model_version=r["model_version"]))
    db.commit()
print(f"scored {len(todo)} unfinished projects (delay and cost)")
