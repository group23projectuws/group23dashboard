"""Spec target: core endpoints answer in under 2 seconds with 1,000 and 10,000 records."""
import time
from datetime import date, timedelta

import pytest

from app.models import Project

SECTORS = ["road", "school", "water", "health", "energy", "bridge"]


def _seed(db, n):
    start = date(2020, 1, 1)
    db.add_all(
        Project(name=f"Project {i}", sector=SECTORS[i % 6], region=f"Region {i % 16}", budget=1000.0 + i,
                planned_start=start + timedelta(days=i % 900), planned_end=start + timedelta(days=i % 900 + 365))
        for i in range(n)
    )
    db.commit()


def _timed(fn):
    t = time.perf_counter()
    r = fn()
    return r, time.perf_counter() - t


@pytest.mark.parametrize("n", [1_000, 10_000])
def test_endpoints_under_two_seconds(client, admin, db, n):
    _seed(db, n)
    calls = {
        "list": lambda: client.get("/api/projects?page_size=200", headers=admin),
        "filter": lambda: client.get("/api/projects?sector=road&region=Region 3", headers=admin),
        "search+sort": lambda: client.get("/api/projects?q=Project 99&sort=budget&desc=true", headers=admin),
        "last page": lambda: client.get(f"/api/projects?page={n // 200}&page_size=200", headers=admin),
        "single": lambda: client.get("/api/projects/1", headers=admin),
    }
    for name, call in calls.items():
        r, seconds = _timed(call)
        assert r.status_code == 200, name
        assert seconds < 2, f"{name} took {seconds:.2f}s with {n} rows"


def test_import_10000_rows_under_two_seconds(client, admin):
    rows = ["name,sector,region,budget,planned_start,planned_end"]
    rows += [f"P{i},road,R{i % 16},1000,2026-01-01,2026-12-31" for i in range(10_000)]
    r, seconds = _timed(lambda: client.post(
        "/api/import/projects", files={"file": ("p.csv", "\n".join(rows).encode())}, headers=admin))
    assert r.json()["accepted"] == 10_000
    assert seconds < 2, f"import took {seconds:.2f}s"
