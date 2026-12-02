import io
from datetime import datetime

from openpyxl import Workbook

HEADER = "name,sector,region,budget,planned_start,planned_end,change_orders,status,actual_end,actual_cost\n"
GOOD = "Ring Road,road,Accra,1000,2026-01-01,2026-12-31,2,completed,2027-01-10,1200\n"


def _post(client, headers, content, name="p.csv"):
    if isinstance(content, str):
        content = content.encode()
    return client.post("/api/import/projects", files={"file": (name, content)}, headers=headers)


def test_requires_admin(client, analyst):
    assert client.post("/api/import/projects", files={"file": ("p.csv", b"x")}).status_code == 401
    assert _post(client, analyst, HEADER + GOOD).status_code == 403


def test_clean_csv_is_imported(client, admin):
    r = _post(client, admin, HEADER + GOOD)
    assert r.status_code == 200
    body = r.json()
    assert (body["total_rows"], body["accepted"], body["rejected"]) == (1, 1, 0)
    assert body["quality"] == {"validity_pct": 100.0, "completeness_pct": 100.0, "consistency_pct": 100.0}
    p = client.get("/api/projects", headers=admin).json()["items"][0]
    assert p["delay_days"] == 10 and p["overrun"] is True and p["funding_delay_days"] == 0


def test_bad_rows_rejected_good_rows_kept(client, admin):
    rows = (
        GOOD
        + "Bad Sector,airport,Accra,10,2026-01-01,2026-02-01,0,planned,,\n"
        + "Backwards,road,Accra,10,2026-05-01,2026-02-01,0,planned,,\n"
        + GOOD  # duplicate within the file
        + ",school,Kumasi,10,2026-01-01,2026-02-01,0,planned,,\n"
    )
    body = _post(client, admin, HEADER + rows).json()
    assert (body["total_rows"], body["accepted"], body["rejected"]) == (5, 1, 4)
    by_row = {r["row"]: r for r in body["rejections"]}
    assert by_row[3]["kind"] == "invalid" and "sector" in by_row[3]["reasons"][0]
    assert by_row[4]["kind"] == "inconsistent" and "planned_end" in by_row[4]["reasons"][0]
    assert by_row[5]["kind"] == "inconsistent" and "Duplicate" in by_row[5]["reasons"][0]
    assert by_row[6]["kind"] == "invalid"
    q = body["quality"]
    assert q["validity_pct"] == 60.0 and q["consistency_pct"] == 60.0 and q["completeness_pct"] == 96.7
    assert client.get("/api/projects", headers=admin).json()["total"] == 1


def test_duplicate_of_existing_project_rejected(client, admin):
    assert _post(client, admin, HEADER + GOOD).json()["accepted"] == 1
    body = _post(client, admin, HEADER + GOOD).json()
    assert body["accepted"] == 0 and "Duplicate" in body["rejections"][0]["reasons"][0]


def test_missing_required_column_rejects_file(client, admin):
    r = _post(client, admin, "name,sector\nA,road\n")
    assert r.status_code == 422 and "region" in r.json()["detail"]


def test_wrong_file_type_and_empty_file(client, admin):
    assert _post(client, admin, "x", name="p.txt").status_code == 422
    assert _post(client, admin, "", name="p.csv").status_code == 422


def test_xlsx_import(client, admin):
    wb = Workbook()
    ws = wb.active
    ws.append(["Name", "Sector", "Region", "Budget", "Planned_Start", "Planned_End", "Change_Orders"])
    ws.append(["Clinic", "health", "Tamale", 500.5, datetime(2026, 3, 1), datetime(2026, 9, 1), 3])
    buf = io.BytesIO()
    wb.save(buf)
    body = _post(client, admin, buf.getvalue(), name="p.xlsx").json()
    assert body["accepted"] == 1 and body["rejected"] == 0
    assert client.get("/api/projects", headers=admin).json()["items"][0]["change_orders"] == 3


def test_file_over_5mb_rejected(client, admin):
    assert _post(client, admin, b"x" * (5 * 1024 * 1024 + 1)).status_code == 413
