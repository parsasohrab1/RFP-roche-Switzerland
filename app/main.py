from pathlib import Path
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/"data"/"processed"
app=FastAPI(title="OphthaBridge AI",version="0.2.0",description="Research-only ophthalmology RWD quality platform.")
from app.security import router as auth_router
app.include_router(auth_router)
app.mount("/static",StaticFiles(directory=str(ROOT/"static")),name="static")
@app.get("/",response_class=HTMLResponse)
def home(): return (ROOT/"static"/"index.html").read_text(encoding="utf-8")
@app.get("/api/health")
def health(): return {"status":"ok","mode":"research_demo","clinical_use":False}
@app.get("/api/datasets")
def datasets(): return [{"file":p.name,"synthetic":"synthetic" in p.name} for p in DATA.glob("*.csv")] if DATA.exists() else []
@app.get("/api/summary")
def summary():
 files=list(DATA.glob("*.csv")) if DATA.exists() else []
 if not files:return {"datasets":0,"records":0,"message":"Run scripts/generate_synthetic.py"}
 df=pd.concat([pd.read_csv(p) for p in files],ignore_index=True)
 return {"datasets":len(files),"records":len(df),"columns":list(df.columns)}
@app.get("/api/coverage")
def coverage():
 files=list(DATA.glob("*.csv")) if DATA.exists() else []
 if not files:return {"fields":[],"message":"No processed cohort available"}
 df=pd.concat([pd.read_csv(p) for p in files],ignore_index=True)
 return {"records":len(df),"fields":[{"field":c,"observed":int(df[c].notna().sum()),"missing":int(df[c].isna().sum()),"coverage":round(float(df[c].notna().mean()),4)} for c in df.columns]}
@app.post("/api/ingest/csv")
def ingest_csv(): raise HTTPException(403,"Use offline ingestion after governance approval; public upload is disabled.")
@app.get("/api/audit")
def audit():
 p=ROOT/"data"/"audit.log"
 return {"events":p.read_text().splitlines()[-100:] if p.exists() else []}
