from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Project, User


def make_project(**kw):
    base = dict(name="Ring Road", sector="road", region="Accra", budget=1000.0,
                planned_start=date(2026, 1, 1), planned_end=date(2026, 12, 31))
    return Project(**{**base, **kw})


def test_project_roundtrip_with_defaults(db):
    db.add(make_project())
    db.commit()
    p = db.query(Project).one()
    assert p.name == "Ring Road" and p.planned_end == date(2026, 12, 31)
    assert p.change_orders == 0 and p.status == "planned" and p.actual_end is None


def test_duplicate_project_rejected(db):
    db.add(make_project())
    db.commit()
    db.add(make_project())
    with pytest.raises(IntegrityError):
        db.commit()


def test_user_defaults_and_unique_email(db):
    db.add(User(email="a@b.co", password_hash="x"))
    db.commit()
    assert db.query(User).filter_by(email="a@b.co").one().role == "analyst"
    db.add(User(email="a@b.co", password_hash="y"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_child_tables_roundtrip(db):
    from app.models import Contract, Milestone, Prediction
    p = make_project()
    db.add(p)
    db.commit()
    db.add_all([
        Contract(project_id=p.id, contractor="Acme", value=900.0),
        Milestone(project_id=p.id, name="Foundation", planned_date=date(2026, 3, 1)),
        Prediction(project_id=p.id, kind="delay", score=0.72, band="High",
                   reasons=[{"feature": "change_orders", "impact": 0.14}], model_version="delay-rf-0.1"),
    ])
    db.commit()
    assert db.query(Prediction).one().reasons[0]["feature"] == "change_orders"
    assert db.query(Contract).one().signed_date is None
