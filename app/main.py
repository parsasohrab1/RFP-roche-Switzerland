from pathlib import Path
import pandas as pd
from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.quality import profile_dataframe
from app.registry import router as registry_router
from app.cohorts import router as cohorts_router
from app.model_registry import router as models_router

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
app = FastAPI(
    title="OphthaBridge AI",
    version="0.3.0",
    description="Research-only ophthalmology real-world data quality and evidence platform.",
)

from app.security import router as auth_router
app.include_router(auth_router)
app.include_router(registry_router)
app.include_router(cohorts_router)
app.include_router(models_router)
app.mount("/static", StaticFiles(directory=str(ROOT / "static")), name="static")


@app.get("/", response_class=HTMLResponse)
def home():
    return (ROOT / "static" / "index.html").read_text(encoding="utf-8")


@app.get("/api/health")
def health():
    return {"status": "ok", "mode": "research_demo", "clinical_use": False}


@app.get("/api/datasets")
def datasets():
    result = []
    for path in sorted(DATA.glob("*.csv")) if DATA.exists() else []:
        result.append({"file": path.name, "synthetic": "synthetic" in path.name.lower()})
    return result


@app.get("/api/summary")
def summary():
    files = list(DATA.glob("*.csv")) if DATA.exists() else []
    if not files:
        return {"datasets": 0, "records": 0, "message": "Run scripts/generate_synthetic.py"}
    records = 0
    for path in files:
        try:
            records += len(pd.read_csv(path))
        except (OSError, pd.errors.ParserError, UnicodeDecodeError):
            continue
    return {"datasets": len(files), "records": records}


@app.get("/api/coverage")
def coverage():
    files = list(DATA.glob("*.csv")) if DATA.exists() else []
    if not files:
        return {"fields": [], "message": "No processed cohort available"}
    frames = []
    for path in files:
        try:
            frames.append(pd.read_csv(path))
        except (OSError, pd.errors.ParserError, UnicodeDecodeError):
            continue
    if not frames:
        return {"fields": [], "message": "No readable processed cohort available"}
    df = pd.concat(frames, ignore_index=True, sort=False)
    rows = len(df)
    return {
        "records": rows,
        "fields": [
            {
                "field": str(column),
                "observed": int(df[column].notna().sum()),
                "missing": int(df[column].isna().sum()),
                "coverage": round(float(df[column].notna().mean()), 4) if rows else 0.0,
            }
            for column in df.columns
        ],
    }


@app.get("/api/quality")
def quality():
    """Return aggregate quality signals separately for each local CSV dataset."""
    results = []
    for path in sorted(DATA.glob("*.csv")) if DATA.exists() else []:
        try:
            frame = pd.read_csv(path)
        except (OSError, pd.errors.ParserError, UnicodeDecodeError):
            results.append({"dataset": path.name, "status": "unreadable"})
            continue
        results.append({"dataset": path.name, **profile_dataframe(frame)})
    return {
        "datasets": results,
        "scope": "aggregate_only",
        "clinical_use": False,
    }


@app.post("/api/ingest/csv")
def ingest_csv():
    raise HTTPException(
        403,
        "Use offline ingestion after governance approval; public upload is disabled.",
    )


@app.get("/api/audit")
def audit(user=Depends(__import__("app.security", fromlist=["require_roles"]).require_roles("admin"))):
    from sqlalchemy import select
    from app.database import SessionLocal
    from app.security import AuditEvent
    with SessionLocal() as db:
        rows = db.scalars(
            select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(100)
        ).all()
        return {
            "events": [
                {
                    "actor": row.actor_email,
                    "action": row.action,
                    "resource": row.resource,
                    "created_at": row.created_at.isoformat(),
                }
                for row in rows
            ]
        }
