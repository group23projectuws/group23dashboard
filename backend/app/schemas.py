from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator


class RegisterIn(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    role: str


# ---- Projects ----
Sector = Literal["road", "school", "water", "health", "energy", "bridge"]
Status = Literal["planned", "active", "completed", "cancelled"]
OVERRUN_THRESHOLD = 0.05  # contract: overrun means more than 5% over budget


class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    sector: Sector
    region: str = Field(min_length=1, max_length=100)
    budget: float = Field(ge=0)
    planned_start: date
    planned_end: date
    change_orders: int = Field(default=0, ge=0)
    funding_delay_days: int = Field(default=0, ge=0)
    status: Status = "planned"
    actual_end: date | None = None
    actual_cost: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def dates_in_order(self):
        if self.planned_end < self.planned_start:
            raise ValueError("planned_end must not be before planned_start")
        if self.actual_end and self.actual_end < self.planned_start:
            raise ValueError("actual_end must not be before planned_start")
        return self


class ProjectOut(ProjectIn):
    model_config = ConfigDict(from_attributes=True)
    id: int

    @computed_field
    @property
    def delay_days(self) -> int | None:
        return (self.actual_end - self.planned_end).days if self.actual_end else None

    @computed_field
    @property
    def delayed(self) -> bool | None:
        return None if self.delay_days is None else self.delay_days > 0

    @computed_field
    @property
    def cost_overrun_pct(self) -> float | None:
        if self.actual_cost is None or not self.budget:
            return None
        return round((self.actual_cost - self.budget) / self.budget, 4)

    @computed_field
    @property
    def overrun(self) -> bool | None:
        pct = self.cost_overrun_pct
        return None if pct is None else pct > OVERRUN_THRESHOLD


class Page(BaseModel):
    items: list[ProjectOut]
    total: int
    page: int
    page_size: int


# ---- Import ----
class RowRejection(BaseModel):
    row: int  # 1-based spreadsheet row; the header is row 1
    kind: Literal["invalid", "inconsistent"]
    reasons: list[str]


class QualityOut(BaseModel):
    validity_pct: float  # rows that passed field-level checks
    completeness_pct: float  # filled cells in the required columns
    consistency_pct: float  # rows free of cross-field conflicts and duplicates


class ImportReport(BaseModel):
    total_rows: int
    accepted: int
    rejected: int
    quality: QualityOut
    rejections: list[RowRejection]


# ---- Summary ----
class KPIs(BaseModel):
    total_projects: int
    total_budget: float
    by_status: dict[str, int]
    completed_projects: int
    delayed_count: int
    overrun_count: int
    delay_rate: float | None  # share of completed projects with an actual_end that finished late
    overrun_rate: float | None  # share of completed projects with an actual_cost over 5% above budget
    avg_delay_days: float | None
    avg_cost_overrun_pct: float | None


class GroupStat(BaseModel):
    group: str
    projects: int
    total_budget: float
    completed: int
    delay_rate: float | None
    overrun_rate: float | None


class AtRisk(BaseModel):
    project_id: int
    name: str
    sector: str
    region: str
    kind: str
    score: float
    band: str
    model_version: str


# ---- Predictions ----
Kind = Literal["delay", "cost"]


class Reason(BaseModel):
    feature: str
    impact: float  # positive pushes risk up


class PredictionIn(BaseModel):
    project_id: int
    kind: Kind
    score: float = Field(ge=0, le=1)
    reasons: list[Reason] = []
    model_version: str = Field(min_length=1, max_length=50)


class PredictionOut(PredictionIn):
    model_config = ConfigDict(from_attributes=True)
    band: str  # derived from score on the server, never supplied by the caller
