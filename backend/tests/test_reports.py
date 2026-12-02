import io

from openpyxl import load_workbook

from tests.test_summary import seed


def test_requires_login(client):
    assert client.get("/api/reports/summary.xlsx").status_code == 401
    assert client.get("/api/reports/summary.pdf").status_code == 401


def test_xlsx_contains_summary_and_projects(client, analyst, db):
    seed(db)
    r = client.get("/api/reports/summary.xlsx", headers=analyst)
    assert r.status_code == 200 and "spreadsheetml" in r.headers["content-type"]
    assert "attachment" in r.headers["content-disposition"]
    wb = load_workbook(io.BytesIO(r.content))
    assert wb.sheetnames == ["KPIs", "By sector", "By region", "Trends", "Projects"]
    kpis = {row[0]: row[1] for row in wb["KPIs"].iter_rows(min_row=3, values_only=True)}
    assert kpis["Total projects"] == 5 and kpis["Delay rate"] == 0.5
    projects = list(wb["Projects"].iter_rows(min_row=2, values_only=True))
    assert len(projects) == 5 and projects[0][1] == "late+over" and projects[0][12] == 10


def test_xlsx_respects_filters(client, analyst, db):
    seed(db)
    wb = load_workbook(io.BytesIO(client.get("/api/reports/summary.xlsx?sector=school", headers=analyst).content))
    assert wb["Projects"].max_row == 2


def test_pdf_is_a_pdf(client, analyst, db):
    seed(db)
    r = client.get("/api/reports/summary.pdf?region=Accra", headers=analyst)
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    assert r.content.startswith(b"%PDF") and len(r.content) > 1000


def test_pdf_with_no_data(client, analyst):
    assert client.get("/api/reports/summary.pdf", headers=analyst).status_code == 200
