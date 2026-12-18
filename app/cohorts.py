"""Versioned, aggregate-only research cohort definitions."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import DateTime, Integer, String, JSON, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.database import Base, engine, get_db
from app.security import User, audit, require_roles

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "processed"
ALLOWED_FIELDS = {
    "diagnosis_code": "category",
    "modality": "category",
    "site_id": "category",
    "age_band": "category",
    "laterality": "category",
    "followup_days": "numeric",
    "visual_acuity": "numeric",
    "central_subfield_thickness": "numeric",
}
ROLE_READ = ("admin", "clinician", "analyst", "viewer")
ROLE_WRITE = ("admin", "clinician", "analyst")


class CohortDefinition(Base):
    __tablename__ = "cohort_definitions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cohort_key: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(200))
    dataset_file: Mapped[str] = mapped_column(String(255))
    criteria: Mapped[list] = mapped_column(JSON)
    definition_version: Mapped[str] = mapped_column(String(40))
    created_by: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


Base.metadata.create_all(bind=engine)
router = APIRouter(prefix="/api/cohorts", tags=["research cohorts"])


class Criterion(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    field: str
    operator: Literal["eq", "in", "gte", "lte", "between"]
    value: str | float | int | list[str] | list[float] | list[int]

    @model_validator(mode="after")
    def validate_field_operator(self):
        kind = ALLOWED_FIELDS.get(self.field)
        if kind is None:
            raise ValueError("Field is not available for cohort filtering")
        if kind == "category" and self.operator not in {"eq", "in"}:
            raise ValueError("Categorical fields support eq and in only")
        if kind == "numeric" and self.operator not in {"gte", "lte", "between"}:
            raise ValueError("Numeric fields support gte, lte and between only")
        if kind == "category":
            values = self.value if self.operator == "in" else [self.value]
            if any(not isinstance(item, str) or len(item) > 120 for item in values):
                raise ValueError("Categorical values must be strings of at most 120 characters")
        if self.operator == "in":
            if not isinstance(self.value, list) or not self.value or len(self.value) > 50:
                raise ValueError("in requires a non-empty list of at most 50 values")
        elif self.operator == "between":
            if not isinstance(self.value, list) or len(self.value) != 2:
                raise ValueError("between requires exactly two numeric bounds")
            if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in self.value):
                raise ValueError("between bounds must be numeric")
            if self.value[0] > self.value[1]:
                raise ValueError("between lower bound must not exceed upper bound")
        elif kind == "numeric":
            if not isinstance(self.value, (int, float)) or isinstance(self.value, bool):
                raise ValueError("Numeric criterion requires a numeric value")
        elif isinstance(self.value, list):
            raise ValueError("eq requires one categorical value")
        return self


class CohortCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    cohort_key: str = Field(min_length=3, max_length=100, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._:-]*$")
    display_name: str = Field(min_length=2, max_length=200)
    dataset_file: str = Field(min_length=1, max_length=255)
    definition_version: str = Field(default="1.0.0", min_length=1, max_length=40)
    criteria: list[Criterion] = Field(default_factory=list, max_length=20)


def _dataset_path(filename: str) -> Path:
    # Only a single existing CSV filename under the approved processed-data directory is allowed.
    if Path(filename).name != filename or not filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="dataset_file must be a CSV filename")
    root = DATA_DIR.resolve()
    path = (root / filename).resolve()
    if path.parent != root or not path.is_file():
        raise HTTPException(status_code=404, detail="Processed dataset not found")
    return path


def _apply_criteria(frame: pd.DataFrame, criteria: list[dict]) -> pd.DataFrame:
    selected = frame
    for criterion in criteria:
        field, op, value = criterion["field"], criterion["operator"], criterion["value"]
        if field not in selected.columns:
            raise HTTPException(status_code=422, detail=f"Dataset does not contain field: {field}")
        series = selected[field]
        if op == "eq":
            selected = selected[series.astype(str) == str(value)]
        elif op == "in":
            selected = selected[series.astype(str).isin([str(v) for v in value])]
        else:
            numeric = pd.to_numeric(series, errors="coerce")
            if op == "gte":
                selected = selected[numeric >= value]
            elif op == "lte":
                selected = selected[numeric <= value]
            elif op == "between":
                selected = selected[numeric.between(value[0], value[1])]
    return selected


def _iso_utc(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat()


def _serialize(row: CohortDefinition) -> dict:
    return {
        "cohort_key": row.cohort_key,
        "display_name": row.display_name,
        "dataset_file": row.dataset_file,
        "criteria": row.criteria,
        "definition_version": row.definition_version,
        "created_by": row.created_by,
        "created_at": _iso_utc(row.created_at),
    }


@router.get("")
def list_cohorts(
    user: User = Depends(require_roles(*ROLE_READ)),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(CohortDefinition).order_by(CohortDefinition.created_at.desc())).all()
    return {"cohorts": [_serialize(row) for row in rows], "count": len(rows)}


@router.post("", status_code=201)
def create_cohort(
    body: CohortCreate,
    request: Request,
    user: User = Depends(require_roles(*ROLE_WRITE)),
    db: Session = Depends(get_db),
):
    path = _dataset_path(body.dataset_file)
    try:
        frame = pd.read_csv(path)
    except (OSError, pd.errors.ParserError, UnicodeDecodeError):
        raise HTTPException(status_code=422, detail="Dataset cannot be read")
    criteria = [item.model_dump() for item in body.criteria]
    selected = _apply_criteria(frame, criteria)
    row = CohortDefinition(
        cohort_key=body.cohort_key,
        display_name=body.display_name,
        dataset_file=body.dataset_file,
        criteria=criteria,
        definition_version=body.definition_version,
        created_by=user.email,
    )
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="cohort_key already exists; definitions are immutable")
    db.refresh(row)
    audit(db, user.email, "create_cohort", body.cohort_key,
          request.client.host if request.client else "")
    return {
        **_serialize(row),
        "preview": {
            "matching_records": int(len(selected)) if len(selected) >= 5 else None,
            "dataset_records": int(len(frame)),
            "match_fraction": round(float(len(selected) / len(frame)), 6) if len(selected) >= 5 and len(frame) else None,
            "count_suppressed": len(selected) < 5,
            "synthetic_status": (
                True if len(selected) and selected["is_synthetic"].eq(True).all()
                else False if len(selected) and selected["is_synthetic"].eq(False).all()
                else "mixed_or_unknown"
            ) if "is_synthetic" in selected.columns and len(selected) else "empty_or_unknown",
            "output_policy": "aggregate_only_no_patient_level_rows",
        },
    }


@router.get("/{cohort_key}/preview")
def preview_cohort(
    cohort_key: str,
    user: User = Depends(require_roles(*ROLE_READ)),
    db: Session = Depends(get_db),
):
    row = db.scalar(select(CohortDefinition).where(CohortDefinition.cohort_key == cohort_key))
    if row is None:
        raise HTTPException(status_code=404, detail="Cohort not found")
    frame = pd.read_csv(_dataset_path(row.dataset_file))
    selected = _apply_criteria(frame, row.criteria)
    return {
        "cohort_key": row.cohort_key,
        "definition_version": row.definition_version,
        "matching_records": int(len(selected)) if len(selected) >= 5 else None,
        "dataset_records": int(len(frame)),
        "match_fraction": round(float(len(selected) / len(frame)), 6) if len(selected) >= 5 and len(frame) else None,
        "count_suppressed": len(selected) < 5,
        "field_completeness": {
            str(column): round(float(selected[column].notna().mean()), 6) if len(selected) >= 5 else None
            for column in selected.columns
            if column not in {"record_id"}
        },
        "output_policy": "aggregate_only_no_patient_level_rows",
        "clinical_use": False,
    }
