"""Delay and cost-overrun models: train, save, load, score with per-feature reasons.

`delay` predicts P(actual_end after planned_end); `cost` predicts P(overrun > 5%) and also an expected
overrun percentage for what-if scenarios. Both are regularised linear models: in 5-fold cross-validation
they beat random forests and gradient boosting on this data (see train_models.py). Reasons are SHAP
contributions (exact for a linear model) summed per original feature.
"""
from pathlib import Path

import joblib
import numpy as np
import shap
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .features import CATEGORICAL, FEATURES, NUMERIC, frame

MODEL_DIR = Path(__file__).resolve().parents[2] / "model_files"
VERSIONS = {"delay": "delay-logit-0.2", "cost": "cost-logit-0.2"}
SEED = 23


def _pipeline(estimator, scale: bool = False) -> Pipeline:
    prep = ColumnTransformer(
        [("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL), ("num", StandardScaler() if scale else "passthrough", NUMERIC)]
    )
    return Pipeline([("prep", prep), ("est", estimator)])


def classifier() -> Pipeline:
    return _pipeline(LogisticRegression(C=1.0, max_iter=2000), scale=True)


def forest_classifier() -> Pipeline:
    """Comparison model only; not used for scoring."""
    return _pipeline(RandomForestClassifier(n_estimators=300, min_samples_leaf=5, random_state=SEED, n_jobs=-1))


def regressor() -> Pipeline:
    return _pipeline(Ridge(alpha=10.0), scale=True)


def save(kind: str, clf: Pipeline, X, reg: Pipeline | None = None) -> None:
    background = clf.named_steps["prep"].transform(X)[:100]
    MODEL_DIR.mkdir(exist_ok=True)
    joblib.dump({"clf": clf, "reg": reg, "version": VERSIONS[kind], "background": background}, MODEL_DIR / f"{kind}.joblib")


_cache: dict[str, dict] = {}


def load(kind: str) -> dict:
    if kind not in _cache:
        path = MODEL_DIR / f"{kind}.joblib"
        if not path.exists():
            raise FileNotFoundError(f"No trained {kind} model. Run: python train_models.py")
        _cache[kind] = joblib.load(path)
    return _cache[kind]


def _origin(name: str) -> str:
    """'cat__sector_road' -> 'sector', 'num__budget' -> 'budget'."""
    name = name.split("__", 1)[1]
    for c in CATEGORICAL:
        if name.startswith(c + "_"):
            return c
    return name


def score(kind: str, projects: list, top: int = 3) -> list[dict]:
    """One result per project: score (0 to 1), expected overrun (cost only) and the top reasons."""
    bundle = load(kind)
    clf = bundle["clf"]
    X = frame(projects)
    probs = clf.predict_proba(X)[:, 1]
    expected = bundle["reg"].predict(X) if bundle["reg"] is not None else [None] * len(X)
    Xt = clf.named_steps["prep"].transform(X)
    est = clf.named_steps["est"]
    sv = shap.LinearExplainer((est.coef_[0], est.intercept_[0]), bundle["background"]).shap_values(Xt)
    origins = [_origin(n) for n in clf.named_steps["prep"].get_feature_names_out()]
    out = []
    for i in range(len(X)):
        agg: dict[str, float] = {}
        for o, v in zip(origins, sv[i]):
            agg[o] = agg.get(o, 0.0) + float(v)
        reasons = sorted(agg.items(), key=lambda kv: -abs(kv[1]))[:top]
        out.append({
            "score": float(np.clip(probs[i], 0, 1)),
            "expected_overrun_pct": None if expected[i] is None else float(expected[i]),
            "model_version": bundle["version"],
            "reasons": [{"feature": f, "impact": round(v, 4)} for f, v in reasons],
        })
    return out
