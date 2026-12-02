from app.models import Prediction, Project
from datetime import date

START, END = date(2026, 1, 1), date(2026, 12, 31)


def add(db, name, sector="road", region="Accra", budget=1000.0, status="completed", actual_end=None, actual_cost=None, start=START):
    p = Project(name=name, sector=sector, region=region, budget=budget, planned_start=start, planned_end=END,
                status=status, actual_end=actual_end, actual_cost=actual_cost)
    db.add(p)
    db.commit()
    return p


def seed(db):
    add(db, "late+over", actual_end=date(2027, 1, 10), actual_cost=1200.0)  # 10 days late, +20%
    add(db, "early+under", actual_end=date(2026, 12, 25), actual_cost=900.0)  # 6 days early, -10%
    add(db, "late, within 5%", sector="school", region="Kumasi", actual_end=date(2027, 1, 1), actual_cost=1040.0)
    add(db, "still running", status="active")
    add(db, "old one", start=date(2025, 1, 1), actual_end=date(2026, 12, 31), actual_cost=1000.0)


def test_requires_login(client):
    for path in ("kpis", "by-sector", "by-region", "trends", "at-risk"):
        assert client.get(f"/api/summary/{path}").status_code == 401


def test_kpis_count_completed_projects_only(client, analyst, db):
    seed(db)
    k = client.get("/api/summary/kpis", headers=analyst).json()
    assert k["total_projects"] == 5 and k["total_budget"] == 5000.0
    assert k["by_status"] == {"completed": 4, "active": 1}
    assert k["completed_projects"] == 4
    assert k["delayed_count"] == 2 and k["delay_rate"] == 0.5  # active project is not in the denominator
    assert k["overrun_count"] == 1 and k["overrun_rate"] == 0.25
    assert k["avg_delay_days"] == 1.2  # (10 - 6 + 1 + 0) / 4


def test_empty_database_has_null_rates(client, analyst):
    k = client.get("/api/summary/kpis", headers=analyst).json()
    assert k["total_projects"] == 0 and k["delay_rate"] is None and k["avg_delay_days"] is None


def test_filters_apply(client, analyst, db):
    seed(db)
    k = client.get("/api/summary/kpis?sector=school", headers=analyst).json()
    assert k["total_projects"] == 1 and k["delay_rate"] == 1.0 and k["overrun_count"] == 0


def test_by_sector_and_region(client, analyst, db):
    seed(db)
    sectors = {s["group"]: s for s in client.get("/api/summary/by-sector", headers=analyst).json()}
    assert sectors["road"]["projects"] == 4 and sectors["school"]["projects"] == 1
    regions = client.get("/api/summary/by-region", headers=analyst).json()
    assert [r["group"] for r in regions] == ["Kumasi", "Accra"]  # worst delay rate first


def test_trends_by_planned_start_year(client, analyst, db):
    seed(db)
    t = client.get("/api/summary/trends", headers=analyst).json()
    assert [r["group"] for r in t] == ["2025", "2026"] and t[0]["delay_rate"] == 0.0


def test_at_risk_uses_latest_prediction_of_unfinished_projects(client, analyst, db):
    assert client.get("/api/summary/at-risk", headers=analyst).json() == []
    seed(db)
    active = db.query(Project).filter_by(name="still running").one()
    done = db.query(Project).filter_by(name="late+over").one()
    for pid, kind, score, band in [(active.id, "delay", 0.2, "Low"), (active.id, "delay", 0.8, "High"),
                                   (done.id, "delay", 0.9, "High"), (active.id, "cost", 0.5, "Medium")]:
        db.add(Prediction(project_id=pid, kind=kind, score=score, band=band, model_version="t"))
    db.commit()
    rows = client.get("/api/summary/at-risk", headers=analyst).json()
    assert [(r["name"], r["score"]) for r in rows] == [("still running", 0.8)]  # latest only; finished excluded
    assert client.get("/api/summary/at-risk?kind=cost", headers=analyst).json()[0]["score"] == 0.5
    assert client.get("/api/summary/at-risk?kind=bogus", headers=analyst).status_code == 422
