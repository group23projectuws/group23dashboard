import pytest

from app.risk import band_for
from tests.test_summary import add


@pytest.mark.parametrize("score,band", [(0.0, "Low"), (0.329, "Low"), (0.33, "Medium"), (0.659, "Medium"), (0.66, "High"), (1.0, "High")])
def test_band_cutoffs(score, band):
    assert band_for(score) == band


def body(pid, **kw):
    return {"project_id": pid, "kind": "delay", "score": 0.72, "model_version": "delay-rf-0.1",
            "reasons": [{"feature": "funding_delay_days", "impact": 0.21}], **kw}


def test_publish_then_read_back(client, admin, analyst, db):
    pid = add(db, "p", status="active").id
    r = client.post("/api/predictions", json=body(pid), headers=admin)
    assert r.status_code == 201 and r.json()["band"] == "High"
    got = client.get(f"/api/predictions/delay/{pid}", headers=analyst).json()
    assert got["score"] == 0.72 and got["reasons"][0]["feature"] == "funding_delay_days"


def test_latest_prediction_wins(client, admin, db):
    pid = add(db, "p", status="active").id
    client.post("/api/predictions", json=body(pid, score=0.8), headers=admin)
    client.post("/api/predictions", json=body(pid, score=0.1), headers=admin)
    r = client.get(f"/api/predictions/delay/{pid}", headers=admin).json()
    assert r["score"] == 0.1 and r["band"] == "Low"


def test_band_cannot_be_supplied_by_caller(client, admin, db):
    pid = add(db, "p").id
    r = client.post("/api/predictions", json=body(pid, score=0.1, band="High"), headers=admin)
    assert r.json()["band"] == "Low"


def test_validation_and_errors(client, admin, analyst, db):
    pid = add(db, "p").id
    assert client.post("/api/predictions", json=body(pid, score=1.5), headers=admin).status_code == 422
    assert client.post("/api/predictions", json=body(pid, kind="other"), headers=admin).status_code == 422
    assert client.post("/api/predictions", json=body(999), headers=admin).status_code == 404
    assert client.get(f"/api/predictions/delay/{pid}", headers=admin).status_code == 404
    assert client.get(f"/api/predictions/bogus/{pid}", headers=admin).status_code == 422


def test_only_admin_can_publish_and_login_needed(client, analyst, db):
    pid = add(db, "p").id
    assert client.post("/api/predictions", json=body(pid), headers=analyst).status_code == 403
    assert client.post("/api/predictions", json=body(pid)).status_code == 401
    assert client.get(f"/api/predictions/delay/{pid}").status_code == 401
