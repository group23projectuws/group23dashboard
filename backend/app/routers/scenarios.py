from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import any_user
from ..ml import model
from ..models import Project
from ..risk import band_for
from ..schemas import Reason, Sector

router = APIRouter(prefix="/api/scenarios", tags=["scenarios"], dependencies=[Depends(any_user)])


class CostScenarioIn(BaseModel):
    """Start from an existing project and change any of its features."""
    project_id: int
    sector: Sector | None = None
    region: str | None = Field(default=None, min_length=1, max_length=100)
    budget: float | None = Field(default=None, ge=0)
    planned_start: date | None = None
    planned_end: date | None = None
    change_orders: int | None = Field(default=None, ge=0)
    funding_delay_days: int | None = Field(default=None, ge=0)


class CostScenarioOut(BaseModel):
    project_id: int
    score: float  # probability of a cost overrun above 5%
    band: str
    expected_overrun_pct: float
    expected_cost: float
    reasons: list[Reason]
    model_version: str


@router.post("/cost", response_model=CostScenarioOut)
def cost_scenario(body: CostScenarioIn, db: Session = Depends(get_db)):
    project = db.get(Project, body.project_id)
    if not project:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    features = {k: getattr(project, k) for k in ("sector", "region", "budget", "planned_start", "planned_end", "change_orders", "funding_delay_days")}
    features.update(body.model_dump(exclude_unset=True, exclude_none=True, exclude={"project_id"}))
    if features["planned_end"] < features["planned_start"]:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "planned_end must not be before planned_start")
    try:
        r = model.score("cost", [features])[0]
    except FileNotFoundError as e:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(e))
    return CostScenarioOut(
        project_id=project.id, score=r["score"], band=band_for(r["score"]),
        expected_overrun_pct=round(r["expected_overrun_pct"], 4),
        expected_cost=round(features["budget"] * (1 + r["expected_overrun_pct"]), 2),
        reasons=r["reasons"], model_version=r["model_version"],
    )
