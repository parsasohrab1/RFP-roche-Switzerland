"""Append-only model cards with explicit evidence and validation status.

This registry stores metadata only; model artifacts and patient-level data are not uploaded.
A status is a declared evidence tier, not a regulatory or clinical approval.
"""
from __future__ import annotations

import math
import re
from datetime import datetime, timezone
from enum import Enum
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import DateTime, Integer, String, JSON, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.database import Base, engine, get_db
from app.security import User, audit, require_roles


class ValidationStatus(str, Enum):
    draft = "draft"
    synthetic_only = "synthetic_only"
    cross_validation_only = "cross_validation_only"
    held_out_evidence_recorded = "held_out_evidence_recorded"
    external_validation_evidence_recorded = "external_validation_evidence_recorded"
    blocked = "blocked"


class ModelCard(Base):
    __tablename__ = "model_cards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    model_key: Mapped[str] = mapped_column(String(100), index=True)
    version: Mapped[str] = mapped_column(String(40))
    task: Mapped[str] = mapped_column(String(200))
    algorithm: Mapped[str] = mapped_column(String(200))
    dataset_key: Mapped[str] = mapped_column(String(100))
    dataset_sha256: Mapped[str] = mapped_column(String(64))
    code_commit: Mapped[str] = mapped_column(String(40))
    artifact_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    evaluation_protocol: Mapped[str] = mapped_column(String(500))
    split_strategy: Mapped[str] = mapped_column(String(200))
    metrics: Mapped[dict] = mapped_column(JSON)
    evidence_uri: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    validation_status: Mapped[str] = mapped_column(String(40), index=True)
    limitations: Mapped[str] = mapped_column(String(2000))
    registered_by: Mapped[str] = mapped_column(String(255))
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


Base.metadata.create_all(bind=engine)
router = APIRouter(prefix="/api/models", tags=["model registry"])
READ_ROLES = ("admin", "clinician", "analyst", "viewer")


def _sha(value: str) -> str:
    value = value.lower()
    if not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError("must be a 64-character hexadecimal SHA-256")
    return value


class ModelCardInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    model_key: str = Field(min_length=3, max_length=100, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._:-]*$")
    version: str = Field(min_length=1, max_length=40)
    task: str = Field(min_length=3, max_length=200)
    algorithm: str = Field(min_length=2, max_length=200)
    dataset_key: str = Field(min_length=3, max_length=100)
    dataset_sha256: str
    code_commit: str = Field(pattern=r"^[0-9a-fA-F]{7,40}$")
    artifact_sha256: str | None = None
    evaluation_protocol: str = Field(min_length=5, max_length=500)
    split_strategy: str = Field(min_length=3, max_length=200)
    metrics: dict[str, float] = Field(default_factory=dict)
    evidence_uri: str | None = Field(default=None, max_length=1000)
    validation_status: ValidationStatus
    limitations: str = Field(min_length=5, max_length=2000)

    @field_validator("dataset_sha256", "artifact_sha256")
    @classmethod
    def validate_hashes(cls, value):
        return _sha(value) if value is not None else value

    @field_validator("metrics")
    @classmethod
    def validate_metrics(cls, value):
        if len(value) > 40:
            raise ValueError("at most 40 metrics may be recorded")
        for key, number in value.items():
            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,59}", key):
                raise ValueError("invalid metric name")
            if isinstance(number, bool) or not math.isfinite(float(number)):
                raise ValueError("metrics must be finite numeric values")
        return value

    @field_validator("evidence_uri")
    @classmethod
    def validate_evidence_uri(cls, value):
        if value is not None:
            parsed = urlparse(value)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                raise ValueError("evidence_uri must be an absolute HTTP(S) URL")
        return value

    @model_validator(mode="after")
    def enforce_evidence_tier(self):
        if self.validation_status in {ValidationStatus.held_out_evidence_recorded, ValidationStatus.external_validation_evidence_recorded}:
            if not self.metrics:
                raise ValueError("verified evaluation status requires recorded metrics")
            if not self.evidence_uri:
                raise ValueError("verified evaluation status requires an evidence URI")
            if not self.dataset_sha256 or not self.evaluation_protocol or not self.split_strategy:
                raise ValueError("verified evaluation requires dataset hash, protocol and split strategy")
        if self.validation_status == ValidationStatus.synthetic_only and "synthetic" not in self.dataset_key.lower():
            raise ValueError("synthetic_only status requires a clearly synthetic dataset key")
        if self.validation_status == ValidationStatus.blocked and self.metrics:
            raise ValueError("blocked models must not publish performance metrics")
        return self


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat()


def _serialize(row: ModelCard) -> dict:
    return {
        "model_key": row.model_key,
        "version": row.version,
        "task": row.task,
        "algorithm": row.algorithm,
        "dataset_key": row.dataset_key,
        "dataset_sha256": row.dataset_sha256,
        "code_commit": row.code_commit,
        "artifact_sha256": row.artifact_sha256,
        "evaluation_protocol": row.evaluation_protocol,
        "split_strategy": row.split_strategy,
        "metrics": row.metrics,
        "evidence_uri": row.evidence_uri,
        "validation_status": row.validation_status,
        "limitations": row.limitations,
        "registered_by": row.registered_by,
        "registered_at": _iso(row.registered_at),
        "clinical_use": False,
        "status_semantics": "declared_evidence_tier_not_independent_certification_or_regulatory_approval",
    }


@router.get("")
def list_models(
    user: User = Depends(require_roles(*READ_ROLES)),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(ModelCard).order_by(ModelCard.registered_at.desc())).all()
    return {"models": [_serialize(row) for row in rows], "count": len(rows), "clinical_use": False}


@router.post("", status_code=201)
def register_model(
    body: ModelCardInput,
    request: Request,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    row = ModelCard(**body.model_dump(), registered_by=admin.email)
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Model card could not be registered")
    db.refresh(row)
    audit(db, admin.email, "register_model_card", f"{body.model_key}:{body.version}",
          request.client.host if request.client else "")
    return _serialize(row)
