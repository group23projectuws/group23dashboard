BODY = {"name": "Ring Road", "sector": "road", "region": "Accra", "budget": 1000.0,
        "planned_start": "2026-01-01", "planned_end": "2026-12-31"}


def test_requires_login(client):
    assert client.get("/api/projects").status_code == 401
    assert client.get("/api/projects/1").status_code == 401


def test_analyst_can_read_but_not_write(client, admin, analyst):
    pid = client.post("/api/projects", json=BODY, headers=admin).json()["id"]
    assert client.get(f"/api/projects/{pid}", headers=analyst).status_code == 200
    assert client.get("/api/projects", headers=analyst).status_code == 200
    assert client.post("/api/projects", json={**BODY, "name": "X"}, headers=analyst).status_code == 403
    assert client.put(f"/api/projects/{pid}", json=BODY, headers=analyst).status_code == 403
    assert client.delete(f"/api/projects/{pid}", headers=analyst).status_code == 403


def test_crud_roundtrip(client, admin):
    r = client.post("/api/projects", json=BODY, headers=admin)
    assert r.status_code == 201
    pid = r.json()["id"]
    assert client.get(f"/api/projects/{pid}", headers=admin).json()["name"] == "Ring Road"
    r = client.put(f"/api/projects/{pid}", json={**BODY, "budget": 2000}, headers=admin)
    assert r.status_code == 200 and r.json()["budget"] == 2000
    assert client.delete(f"/api/projects/{pid}", headers=admin).status_code == 204
    assert client.get(f"/api/projects/{pid}", headers=admin).status_code == 404


def test_missing_project_404s(client, admin):
    assert client.put("/api/projects/999", json=BODY, headers=admin).status_code == 404
    assert client.delete("/api/projects/999", headers=admin).status_code == 404


def test_delayed_and_overrun_fields(client, admin):
    body = {**BODY, "actual_end": "2027-01-30", "actual_cost": 1200.0, "status": "completed"}
    p = client.post("/api/projects", json=body, headers=admin).json()
    assert p["delay_days"] == 30 and p["delayed"] is True
    assert p["cost_overrun_pct"] == 0.2 and p["overrun"] is True


def test_overrun_threshold_is_five_percent(client, admin):
    at = client.post("/api/projects", json={**BODY, "name": "A", "actual_cost": 1050.0}, headers=admin).json()
    over = client.post("/api/projects", json={**BODY, "name": "B", "actual_cost": 1051.0}, headers=admin).json()
    assert at["overrun"] is False and over["overrun"] is True


def test_early_finish_is_not_delayed(client, admin):
    p = client.post("/api/projects", json={**BODY, "actual_end": "2026-12-20"}, headers=admin).json()
    assert p["delay_days"] == -11 and p["delayed"] is False


def test_unfinished_project_has_no_outcome(client, admin):
    p = client.post("/api/projects", json=BODY, headers=admin).json()
    assert p["delay_days"] is None and p["delayed"] is None
    assert p["cost_overrun_pct"] is None and p["overrun"] is None


def test_invalid_input_rejected(client, admin):
    bad = [
        {"budget": -5},
        {"planned_end": "2025-01-01"},
        {"sector": "casino"},
        {"name": ""},
        {"change_orders": -1},
        {"actual_cost": -1},
        {"actual_end": "2025-06-01"},
        {"planned_start": "not-a-date"},
    ]
    for change in bad:
        r = client.post("/api/projects", json={**BODY, **change}, headers=admin)
        assert r.status_code == 422, change


def test_duplicate_rejected_on_create_and_update(client, admin):
    client.post("/api/projects", json=BODY, headers=admin)
    assert client.post("/api/projects", json=BODY, headers=admin).status_code == 409
    other = client.post("/api/projects", json={**BODY, "name": "Other"}, headers=admin).json()
    assert client.put(f"/api/projects/{other['id']}", json=BODY, headers=admin).status_code == 409


def _seed(client, admin, n=25):
    for i in range(n):
        client.post("/api/projects", headers=admin, json={
            **BODY, "name": f"Road {i}", "sector": "road" if i % 2 else "school", "budget": 100 + i})


def test_filter_and_paginate(client, admin):
    _seed(client, admin)
    r = client.get("/api/projects?sector=road&page_size=5&page=3", headers=admin).json()
    assert r["total"] == 12 and len(r["items"]) == 2 and r["page"] == 3
    assert client.get("/api/projects?page_size=500", headers=admin).status_code == 422
    assert client.get("/api/projects?page=0", headers=admin).status_code == 422


def test_pages_do_not_overlap(client, admin):
    _seed(client, admin)
    ids = []
    for page in (1, 2, 3):
        ids += [p["id"] for p in client.get(f"/api/projects?page_size=10&page={page}&sort=sector", headers=admin).json()["items"]]
    assert len(ids) == 25 == len(set(ids))


def test_search_and_sort(client, admin):
    _seed(client, admin)
    assert client.get("/api/projects?q=road 7", headers=admin).json()["total"] == 1
    top = client.get("/api/projects?sort=budget&desc=true&page_size=1", headers=admin).json()["items"][0]
    assert top["budget"] == 124


def test_search_wildcards_are_literal(client, admin):
    _seed(client, admin)
    assert client.get("/api/projects", params={"q": "%"}, headers=admin).json()["total"] == 0


def test_sql_injection_attempts_are_inert(client, admin):
    client.post("/api/projects", json=BODY, headers=admin)
    assert client.get("/api/projects", params={"q": "' OR 1=1 --"}, headers=admin).json()["total"] == 0
    assert client.get("/api/projects", params={"sector": "road' OR '1'='1"}, headers=admin).json()["total"] == 0
    assert client.get("/api/projects?sort=id;DROP TABLE projects", headers=admin).status_code == 422
    assert client.get("/api/projects", headers=admin).json()["total"] == 1
