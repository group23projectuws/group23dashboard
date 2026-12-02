import io
from datetime import date

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from openpyxl import Workbook
from openpyxl.styles import Font
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import any_user
from ..schemas import ProjectOut
from . import summary

router = APIRouter(prefix="/api/reports", tags=["reports"], dependencies=[Depends(any_user)])

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
PERCENT_KPIS = {"Delay rate", "Overrun rate", "Average cost overrun"}
GROUP_HEADER = ["Group", "Projects", "Total budget", "Completed", "Delay rate", "Overrun rate"]
PROJECT_HEADER = [
    "ID", "Name", "Sector", "Region", "Budget", "Planned start", "Planned end", "Status",
    "Change orders", "Funding delay days", "Actual end", "Actual cost", "Delay days", "Delayed",
    "Cost overrun %", "Overrun",
]


def _pct(value: float | None) -> str:
    return "n/a" if value is None else f"{value * 100:.1f}%"


def _group_row(s) -> list:
    return [s.group, s.projects, s.total_budget, s.completed, s.delay_rate, s.overrun_rate]


def _kpi_rows(k) -> list[tuple[str, object]]:
    return [
        ("Total projects", k.total_projects),
        ("Total budget", k.total_budget),
        ("Completed projects", k.completed_projects),
        ("Delayed (completed)", k.delayed_count),
        ("Over budget by more than 5% (completed)", k.overrun_count),
        ("Delay rate", k.delay_rate),
        ("Overrun rate", k.overrun_rate),
        ("Average delay days", k.avg_delay_days),
        ("Average cost overrun", k.avg_cost_overrun_pct),
    ]


def _data(db: Session, sector, region, status):
    k = summary.kpis(sector, region, status, db)
    groups = {
        "By sector": summary.by_sector(sector, region, status, db),
        "By region": summary.by_region(sector, region, status, db),
        "Trends": summary.trends(sector, region, status, db),
    }
    projects = [ProjectOut.model_validate(p) for p in db.scalars(summary._filtered(sector, region, status).order_by("id"))]
    return k, groups, projects


def _filter_text(sector, region, status) -> str:
    parts = [f"{n}: {v}" for n, v in (("sector", sector), ("region", region), ("status", status)) if v]
    return ", ".join(parts) or "none"


@router.get("/summary.xlsx")
def summary_xlsx(sector: str | None = None, region: str | None = None, status: str | None = None, db: Session = Depends(get_db)):
    k, groups, projects = _data(db, sector, region, status)
    wb = Workbook()
    ws = wb.active
    ws.title = "KPIs"
    ws.append(["Group 23 project summary", f"Generated {date.today().isoformat()}", f"Filters: {_filter_text(sector, region, status)}"])
    ws.append([])
    for label, value in _kpi_rows(k):
        ws.append([label, value])
    for name, stats in groups.items():
        sheet = wb.create_sheet(name)
        sheet.append(GROUP_HEADER)
        for s in stats:
            sheet.append(_group_row(s))
    sheet = wb.create_sheet("Projects")
    sheet.append(PROJECT_HEADER)
    for p in projects:
        sheet.append([
            p.id, p.name, p.sector, p.region, p.budget, p.planned_start, p.planned_end, p.status,
            p.change_orders, p.funding_delay_days, p.actual_end, p.actual_cost, p.delay_days, p.delayed,
            p.cost_overrun_pct, p.overrun,
        ])
    for sheet in wb.worksheets:
        for cell in sheet[1]:
            cell.font = Font(bold=True)
        for col in sheet.columns:
            width = max(len(str(c.value)) if c.value is not None else 0 for c in col)
            sheet.column_dimensions[col[0].column_letter].width = min(max(width + 2, 10), 45)
    buf = io.BytesIO()
    wb.save(buf)
    return Response(buf.getvalue(), media_type=XLSX, headers={"Content-Disposition": 'attachment; filename="g23-summary.xlsx"'})


def _table(rows: list[list]) -> Table:
    t = Table(rows, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3a5f")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f5f9")]),
    ]))
    return t


@router.get("/summary.pdf")
def summary_pdf(sector: str | None = None, region: str | None = None, status: str | None = None, db: Session = Depends(get_db)):
    k, groups, _ = _data(db, sector, region, status)
    styles = getSampleStyleSheet()
    story = [
        Paragraph("Group 23 Project Analytics: Summary Report", styles["Title"]),
        Paragraph(f"Generated {date.today().isoformat()}. Filters: {_filter_text(sector, region, status)}. "
                  "Rates count completed projects only.", styles["Normal"]),
        Spacer(1, 12),
        Paragraph("Key figures", styles["Heading2"]),
    ]
    kpi = [["Measure", "Value"]]
    for label, value in _kpi_rows(k):
        shown = _pct(value) if label in PERCENT_KPIS else ("n/a" if value is None else f"{value:,}")
        kpi.append([label, shown])
    story.append(_table(kpi))
    for name, stats in groups.items():
        story += [Spacer(1, 12), Paragraph(name, styles["Heading2"])]
        rows = [GROUP_HEADER] + [
            [s.group, s.projects, f"{s.total_budget:,.0f}", s.completed, _pct(s.delay_rate), _pct(s.overrun_rate)]
            for s in stats
        ]
        story.append(_table(rows))
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, title="Group 23 summary report").build(story)
    return Response(buf.getvalue(), media_type="application/pdf", headers={"Content-Disposition": 'attachment; filename="g23-summary.pdf"'})
