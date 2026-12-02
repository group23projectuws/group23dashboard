from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import admin_only, any_user
from ..models import Prediction, Project
from ..risk import band_for
from ..schemas import PredictionIn, PredictionOut

router = APIRouter(prefix="/api/predictions", tags=["predictions"])


@router.get("/{kind}/{project_id}", response_model=PredictionOut, dependencies=[Depends(any_user)])
def latest_prediction(kind: Literal["delay", "cost"], project_id: int, db: Session = Depends(get_db)):
    pred = db.scalars(
        select(Prediction).where(Prediction.project_id == project_id, Prediction.kind == kind).order_by(Prediction.id.desc())
    ).first()
    if not pred:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No prediction for this project yet")
    return pred


@router.post("", response_model=PredictionOut, status_code=201, dependencies=[Depends(admin_only)])
def publish_prediction(body: PredictionIn, db: Session = Depends(get_db)):
    if not db.get(Project, body.project_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    pred = Prediction(**body.model_dump(exclude={"reasons"}), reasons=[r.model_dump() for r in body.reasons],
                      band=band_for(body.score))
    db.add(pred)
    db.commit()
    db.refresh(pred)
    return pred
