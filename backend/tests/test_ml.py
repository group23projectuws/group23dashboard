import pytest

from app.ml import model
from app.ml.features import FEATURES, to_row
from app.synthetic import generate
from tests.test_summary import add


@pytest.fixture(scope="module")
def trained(tmp_path_factory):
    """Train small models into a temp dir so tests never touch the real model_files."""
    import numpy as np
    from app.ml.features import frame
    from app.schemas import ProjectOut

    done = [ProjectOut(id=1, **r) for r in generate(400) if r["status"] == "completed"]
    X = frame(done)
    old = model.MODEL_DIR
    model.MODEL_DIR = tmp_path_factory.mktemp("models")
    model._cache.clear()
    model.save("delay", model.classifier().fit(X, [int(p.delayed) for p in done]), X)
    model.save("cost", model.classifier().fit(X, [int(p.overrun) for p in done]), X,
               model.regressor().fit(X, np.array([p.cost_overrun_pct for p in done])))
    yield
    model.MODEL_DIR = old
    model._cache.clear()


def test_features_never_include_outcomes():
    assert not {"actual_end", "actual_cost", "delay_days", "cost_overrun_pct"} & set(FEATURES)
    assert set(to_row(generate(1)[0])) == set(FEATURES)


def test_score_returns_probability_and_reasons(trained):
    r = model.score("delay", generate(5))
    assert len(r) == 5
    for x in r:
        assert 0 <= x["score"] <= 1 and 1 <= len(x["reasons"]) <= 3
        assert x["reasons"][0]["feature"] in FEATURES


def test_riskier_inputs_score_higher(trained):
    base = generate(1)[0] | {"change_orders": 0, "funding_delay_days": 0}
    risky = base | {"change_orders": 7, "funding_delay_days": 200}
    low, high = model.score("delay", [base])[0], model.score("delay", [risky])[0]
    assert high["score"] > low["score"]


def test_cost_scenario_endpoint(client, analyst, db, trained):
    pid = add(db, "p", status="active").id
    r = client.post("/api/scenarios/cost", json={"project_id": pid, "change_orders": 6, "funding_delay_days": 120}, headers=analyst)
    assert r.status_code == 200
    body = r.json()
    assert body["band"] in ("Low", "Medium", "High") and body["expected_cost"] > 0 and body["reasons"]


def test_cost_scenario_errors(client, analyst, db, trained):
    assert client.post("/api/scenarios/cost", json={"project_id": 999}, headers=analyst).status_code == 404
    pid = add(db, "p", status="active").id
    bad = client.post("/api/scenarios/cost", json={"project_id": pid, "planned_end": "1990-01-01"}, headers=analyst)
    assert bad.status_code == 422
    assert client.post("/api/scenarios/cost", json={"project_id": pid}).status_code == 401
