from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import admin_only, any_user
from ..models import Project
from ..schemas import Page, ProjectIn, ProjectOut

router = APIRouter(prefix="/api/projects", tags=["projects"], dependencies=[Depends(any_user)])

SORTABLE = ("id", "name", "sector", "region", "budget", "planned_start", "planned_end")
DUPLICATE = "Duplicate project (same name, region and planned_start)"


def _get_or_404(db: Session, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found")
    return project


def _commit(db: Session):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, DUPLICATE)


@router.get("", response_model=Page)
def list_projects(
    q: str | None = None,
    sector: str | None = None,
    region: str | None = None,
    status_: str | None = Query(None, alias="status"),
    sort: str = "id",
    desc: bool = False,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),
):
    if sort not in SORTABLE:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"sort must be one of {list(SORTABLE)}")
    stmt = select(Project)
    if q:
        stmt = stmt.where(Project.name.icontains(q, autoescape=True))
    if sector:
        stmt = stmt.where(Project.sector == sector)
    if region:
        stmt = stmt.where(Project.region == region)
    if status_:
        stmt = stmt.where(Project.status == status_)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    col = getattr(Project, sort)
    # id breaks ties so pages never repeat or skip rows
    stmt = stmt.order_by(col.desc() if desc else col, Project.id).offset((page - 1) * page_size).limit(page_size)
    return Page(items=db.scalars(stmt).all(), total=total, page=page, page_size=page_size)


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, db: Session = Depends(get_db)):
    return _get_or_404(db, project_id)


@router.post("", response_model=ProjectOut, status_code=201, dependencies=[Depends(admin_only)])
def create_project(body: ProjectIn, db: Session = Depends(get_db)):
    project = Project(**body.model_dump())
    db.add(project)
    _commit(db)
    db.refresh(project)
    return project


@router.put("/{project_id}", response_model=ProjectOut, dependencies=[Depends(admin_only)])
def update_project(project_id: int, body: ProjectIn, db: Session = Depends(get_db)):
    project = _get_or_404(db, project_id)
    for key, value in body.model_dump().items():
        setattr(project, key, value)
    _commit(db)
    db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=204, dependencies=[Depends(admin_only)])
def delete_project(project_id: int, db: Session = Depends(get_db)):
    db.delete(_get_or_404(db, project_id))
    db.commit()
