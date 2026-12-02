from collections import defaultdict
from typing import Callable

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import any_user
from ..models import Prediction, Project
from ..schemas import OVERRUN_THRESHOLD, AtRisk, GroupStat, KPIs

router = APIRouter(prefix="/api/summary", tags=["summary"], dependencies=[Depends(any_user)])


def _filtered(sector: str | None, region: str | None, status: str | None):
    """Optional filters shared by every summary endpoint."""
    stmt = select(Project)
    if sector:
        stmt = stmt.where(Project.sector == sector)
    if region:
        stmt = stmt.where(Project.region == region)
    if status:
        stmt = stmt.where(Project.status == status)
    return stmt


def _rate(part: int, whole: int) -> float | None:
    return round(part / whole, 4) if whole else None


def _delay_days(p: Project) -> int | None:
    return (p.actual_end - p.planned_end).days if p.actual_end else None


def _overrun_pct(p: Project) -> float | None:
    if p.actual_cost is None or not p.budget:
        return None
    return (p.actual_cost - p.budget) / p.budget


def _outcome_rates(projects: list[Project]) -> tuple[int, int, int, int, int]:
    """Rates use completed projects only: (completed, with delay known, delayed, with cost known, overrun)."""
    done = [p for p in projects if p.status == "completed"]
    delays = [d for p in done if (d := _delay_days(p)) is not None]
    overruns = [o for p in done if (o := _overrun_pct(p)) is not None]
    return (
        len(done),
        len(delays),
        sum(d > 0 for d in delays),
        len(overruns),
        sum(o > OVERRUN_THRESHOLD for o in overruns),
    )


def _group_stats(projects: list[Project], key: Callable[[Project], str]) -> list[GroupStat]:
    groups: dict[str, list[Project]] = defaultdict(list)
    for p in projects:
        groups[key(p)].append(p)
    out = []
    for name, members in groups.items():
        completed, n_delay, delayed, n_cost, overrun = _outcome_rates(members)
        out.append(
            GroupStat(
                group=name,
                projects=len(members),
                total_budget=round(sum(p.budget for p in members), 2),
                completed=completed,
                delay_rate=_rate(delayed, n_delay),
                overrun_rate=_rate(overrun, n_cost),
            )
        )
    return out


@router.get("/kpis", response_model=KPIs)
def kpis(sector: str | None = None, region: str | None = None, status: str | None = None, db: Session = Depends(get_db)):
    projects = db.scalars(_filtered(sector, region, status)).all()
    completed, n_delay, delayed, n_cost, overrun = _outcome_rates(projects)
    done = [p for p in projects if p.status == "completed"]
    delays = [d for p in done if (d := _delay_days(p)) is not None]
    overruns = [o for p in done if (o := _overrun_pct(p)) is not None]
    by_status: dict[str, int] = defaultdict(int)
    for p in projects:
        by_status[p.status] += 1
    return KPIs(
        total_projects=len(projects),
        total_budget=round(sum(p.budget for p in projects), 2),
        by_status=dict(by_status),
        completed_projects=completed,
        delayed_count=delayed,
        overrun_count=overrun,
        delay_rate=_rate(delayed, n_delay),
        overrun_rate=_rate(overrun, n_cost),
        avg_delay_days=round(sum(delays) / len(delays), 1) if delays else None,
        avg_cost_overrun_pct=round(sum(overruns) / len(overruns), 4) if overruns else None,
    )


@router.get("/by-sector", response_model=list[GroupStat])
def by_sector(sector: str | None = None, region: str | None = None, status: str | None = None, db: Session = Depends(get_db)):
    stats = _group_stats(db.scalars(_filtered(sector, region, status)).all(), lambda p: p.sector)
    return sorted(stats, key=lambda s: s.group)


@router.get("/by-region", response_model=list[GroupStat])
def by_region(
    sector: str | None = None, region: str | None = None, status: str | None = None, db: Session = Depends(get_db)
):
    """Ranked by delay rate, worst first; regions with no completed projects go last."""
    stats = _group_stats(db.scalars(_filtered(sector, region, status)).all(), lambda p: p.region)
    return sorted(stats, key=lambda s: (s.delay_rate is None, -(s.delay_rate or 0), s.group))


@router.get("/trends", response_model=list[GroupStat])
def trends(
    sector: str | None = None, region: str | None = None, status: str | None = None, db: Session = Depends(get_db)
):
    """Rates by year of planned_start, oldest first. `group` is the year."""
    stats = _group_stats(db.scalars(_filtered(sector, region, status)).all(), lambda p: str(p.planned_start.year))
    return sorted(stats, key=lambda s: s.group)


@router.get("/at-risk", response_model=list[AtRisk])
def at_risk(
    kind: str = Query("delay", pattern="^(delay|cost)$"),
    limit: int = Query(10, ge=1, le=100),
    sector: str | None = None,
    region: str | None = None,
    db: Session = Depends(get_db),
):
    """Unfinished projects with the highest latest prediction score. Empty until models publish predictions."""
    latest = (
        select(Prediction.project_id, func.max(Prediction.id).label("pid"))
        .where(Prediction.kind == kind)
        .group_by(Prediction.project_id)
        .subquery()
    )
    stmt = (
        select(Prediction, Project)
        .join(latest, Prediction.id == latest.c.pid)
        .join(Project, Project.id == Prediction.project_id)
        .where(Project.status.in_(("planned", "active")))
    )
    if sector:
        stmt = stmt.where(Project.sector == sector)
    if region:
        stmt = stmt.where(Project.region == region)
    rows = db.execute(stmt.order_by(Prediction.score.desc(), Project.id).limit(limit)).all()
    return [
        AtRisk(
            project_id=p.id, name=p.name, sector=p.sector, region=p.region,
            kind=pred.kind, score=pred.score, band=pred.band, model_version=pred.model_version,
        )
        for pred, p in rows
    ]
