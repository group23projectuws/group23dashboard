import csv
import io
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from openpyxl import load_workbook
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import admin_only
from ..models import Project
from ..schemas import ImportReport, ProjectIn, QualityOut, RowRejection

router = APIRouter(prefix="/api/import", tags=["import"], dependencies=[Depends(admin_only)])

REQUIRED = ("name", "sector", "region", "budget", "planned_start", "planned_end")
OPTIONAL = ("actual_end", "actual_cost", "change_orders", "funding_delay_days", "status")
MAX_BYTES = 5 * 1024 * 1024


def _cell(value):
    """Blank cells become None so model defaults apply; dates from Excel become plain dates."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, str):
        value = value.strip()
    return None if value in ("", None) else value


def _read_rows(filename: str, data: bytes) -> tuple[list[str], list[dict]]:
    name = filename.lower()
    if name.endswith(".csv"):
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "CSV must be UTF-8 encoded")
        table = list(csv.reader(io.StringIO(text)))
    elif name.endswith(".xlsx"):
        try:
            sheet = load_workbook(io.BytesIO(data), read_only=True, data_only=True).active
            table = [list(r) for r in sheet.iter_rows(values_only=True)]
        except Exception:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Could not read the Excel file")
    else:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Upload a .csv or .xlsx file")
    if not table:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "File is empty")
    header = [str(h).strip().lower() if h is not None else "" for h in table[0]]
    rows = [dict(zip(header, (_cell(c) for c in r))) for r in table[1:] if any(_cell(c) is not None for c in r)]
    return header, rows


def _reason(err: dict) -> str:
    field = err["loc"][0] if err["loc"] else None
    return f"{field}: {err['msg']}" if field else err["msg"].removeprefix("Value error, ")


def _pct(part: int, whole: int) -> float:
    return round(100 * part / whole, 1) if whole else 100.0


@router.post("/projects", response_model=ImportReport)
async def import_projects(file: UploadFile, db: Session = Depends(get_db)):
    data = await file.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "File is larger than 5 MB")
    header, rows = _read_rows(file.filename or "", data)
    missing = [c for c in REQUIRED if c not in header]
    if missing:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"Missing required columns: {missing}")

    known = set(REQUIRED + OPTIONAL)
    seen = set(db.execute(select(Project.name, Project.region, Project.planned_start)).all())
    rejections: list[RowRejection] = []
    to_add: list[Project] = []
    filled = 0

    for i, raw in enumerate(rows, start=2):
        filled += sum(raw.get(c) is not None for c in REQUIRED)
        record = {k: v for k, v in raw.items() if k in known and v is not None}
        try:
            item = ProjectIn(**record)
        except ValidationError as e:
            errors = e.errors()
            # Errors with no field are cross-field checks (e.g. date order)
            kind = "inconsistent" if all(not err["loc"] for err in errors) else "invalid"
            rejections.append(RowRejection(row=i, kind=kind, reasons=[_reason(err) for err in errors]))
            continue
        key = (item.name, item.region, item.planned_start)
        if key in seen:
            rejections.append(
                RowRejection(row=i, kind="inconsistent", reasons=["Duplicate project (same name, region and planned_start)"])
            )
            continue
        seen.add(key)
        to_add.append(Project(**item.model_dump()))

    db.add_all(to_add)
    db.commit()

    total = len(rows)
    invalid = sum(r.kind == "invalid" for r in rejections)
    return ImportReport(
        total_rows=total,
        accepted=len(to_add),
        rejected=len(rejections),
        quality=QualityOut(
            validity_pct=_pct(total - invalid, total),
            completeness_pct=_pct(filled, total * len(REQUIRED)),
            consistency_pct=_pct(total - (len(rejections) - invalid), total),
        ),
        rejections=rejections,
    )
