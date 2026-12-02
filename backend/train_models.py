"""Train the delay and cost models on completed projects: python train_models.py
Prints holdout metrics against a baseline and saves the models to model_files/.
Data is synthetic, so these numbers show the pipeline works, not real-world accuracy."""
import json

import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, mean_absolute_error, roc_auc_score
from sklearn.model_selection import train_test_split
from sqlalchemy import select

from app import models  # noqa: F401
from app.database import SessionLocal
from app.ml import model
from app.ml.features import frame
from app.models import Project
from app.schemas import ProjectOut

with SessionLocal() as db:
    done = [ProjectOut.model_validate(p) for p in db.scalars(select(Project).where(Project.status == "completed"))]

X = frame(done)
targets = {
    "delay": (np.array([p.delayed for p in done], dtype=int), None),
    "cost": (np.array([p.overrun for p in done], dtype=int), np.array([p.cost_overrun_pct for p in done])),
}
report = {"completed_projects": len(done)}
for kind, (y, pct) in targets.items():
    Xtr, Xte, ytr, yte, itr, ite = train_test_split(X, y, np.arange(len(y)), test_size=0.25, random_state=model.SEED, stratify=y)
    clf = model.classifier().fit(Xtr, ytr)
    p = clf.predict_proba(Xte)[:, 1]
    base = DummyClassifier(strategy="prior").fit(Xtr, ytr)
    forest = model.forest_classifier().fit(Xtr, ytr)
    row = {
        "positive_rate": round(float(y.mean()), 3),
        "auc": round(roc_auc_score(yte, p), 3),
        "accuracy": round(accuracy_score(yte, p >= 0.5), 3),
        "baseline_accuracy": round(accuracy_score(yte, base.predict(Xte)), 3),
        "forest_auc": round(roc_auc_score(yte, forest.predict_proba(Xte)[:, 1]), 3),
    }
    reg = None
    if pct is not None:
        reg = model.regressor().fit(Xtr, pct[itr])
        row["overrun_pct_mae"] = round(mean_absolute_error(pct[ite], reg.predict(Xte)), 4)
        row["overrun_pct_baseline_mae"] = round(mean_absolute_error(pct[ite], np.full(len(ite), pct[itr].mean())), 4)
    # Final models use every completed project
    model.save(kind, model.classifier().fit(X, y), X, model.regressor().fit(X, pct) if pct is not None else None)
    report[kind] = row
print(json.dumps(report, indent=2))
