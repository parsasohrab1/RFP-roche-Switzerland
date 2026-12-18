"""Append-only registry for dataset provenance metadata (no patient rows or files)."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import DateTime, Integer, String, Boolean, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.database import Base, engine, get_db
from app.security import User, audit, require_roles


class DatasetRegistration(Base):
    __tablename__ = "dataset_registry"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    dataset_key: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(200))
    source_uri: Mapped[str] = mapped_column(String(1000))
    license_id: Mapped[str] = mapped_column(String(120), default="unknown")
    checksum_sha256: Mapped[str] = mapped_column(String(64), index=True)
    record_count: Mapped[int] = mapped_column(Integer)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    schema_version: Mapped[str] = mapped_column(String(80))
    source_accessed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    registered_by: Mapped[str] = mapped_column(String(255))


Base.metadata.create_all(bind=engine)
router = APIRouter(prefix="/api/registry", tags=["dataset registry"])


class DatasetRegistrationInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    dataset_key: str = Field(min_length=3, max_length=100, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._:-]*$")
    display_name: str = Field(min_length=2, max_length=200)
    source_uri: str = Field(min_length=8, max_length=1000)
    license_id: str = Field(default="unknown", min_length=1, max_length=120)
    checksum_sha256: str = Field(min_length=64, max_length=64)
    record_count: int = Field(ge=0, le=2_000_000_000)
    is_synthetic: bool
    schema_version: str = Field(min_length=1, max_length=80)
    source_accessed_at: datetime

    @field_validator("checksum_sha256")
    @classmethod
    def validate_checksum(cls, value: str) -> str:
        value = value.lower()
        if not re.fullmatch(r"[0-9a-f]{64}", value):
            raise ValueError("checksum_sha256 must be a 64-character hexadecimal SHA-256")
        return value

    @field_validator("source_uri")
    @classmethod
    def require_http_source(cls, value: str) -> str:
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("source_uri must be an absolute HTTP(S) URL")
        return value

    @field_validator("source_accessed_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("source_accessed_at must include a timezone")
        return value.astimezone(timezone.utc)


def _iso_utc(value: datetime | None) -> str | None:
    if value is None:
        return None
    # SQLite drops timezone metadata; registry timestamps are normalized to UTC on write.
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat()


def _serialize(row: DatasetRegistration) -> dict:
    return {
        "dataset_key": row.dataset_key,
        "display_name": row.display_name,
        "source_uri": row.source_uri,
        "license_id": row.license_id,
        "checksum_sha256": row.checksum_sha256,
        "record_count": row.record_count,
        "is_synthetic": row.is_synthetic,
        "schema_version": row.schema_version,
        "source_accessed_at": _iso_utc(row.source_accessed_at),
        "registered_at": _iso_utc(row.registered_at),
        "registered_by": row.registered_by,
        "registry_policy": "append_only_no_patient_level_data",
    }


@router.get("/datasets")
def list_registered_datasets(
    user: User = Depends(require_roles("admin", "clinician", "analyst", "viewer")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(DatasetRegistration).order_by(DatasetRegistration.registered_at.desc())).all()
    return {"datasets": [_serialize(row) for row in rows], "count": len(rows)}


@router.post("/datasets", status_code=201)
def register_dataset(
    body: DatasetRegistrationInput,
    request: Request,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    row = DatasetRegistration(**body.model_dump(), registered_by=admin.email)
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="dataset_key already registered; registry entries are append-only")
    db.refresh(row)
    audit(db, admin.email, "register_dataset", body.dataset_key,
          request.client.host if request.client else "")
    return _serialize(row)
