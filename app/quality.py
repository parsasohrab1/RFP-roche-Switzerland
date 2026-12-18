"""Dataset-level quality profiling with no row-level data returned by the API."""
from __future__ import annotations

import pandas as pd

RANGE_RULES = {
    "visual_acuity": (0.0, 1.0),
    "central_subfield_thickness": (50.0, 1200.0),
    "followup_days": (0.0, None),
}


def profile_dataframe(df: pd.DataFrame) -> dict:
    rows = int(len(df))
    fields = []
    for name in df.columns:
        observed = int(df[name].notna().sum())
        fields.append({
            "field": str(name),
            "observed": observed,
            "missing": rows - observed,
            "completeness": round(observed / rows, 4) if rows else 0.0,
        })

    range_violations = {}
    for field, (lower, upper) in RANGE_RULES.items():
        if field not in df.columns:
            continue
        values = pd.to_numeric(df[field], errors="coerce")
        invalid = values.notna()
        if lower is not None:
            invalid &= values < lower
        if upper is not None:
            invalid |= values > upper
        range_violations[field] = int(invalid.sum())

    id_field = "record_id" if "record_id" in df.columns else (
        "image_id" if "image_id" in df.columns else None
    )
    duplicate_ids = int(df[id_field].duplicated(keep=False).sum()) if id_field else None
    synthetic = None
    if "is_synthetic" in df.columns:
        flags = df["is_synthetic"].dropna().astype(str).str.lower().unique().tolist()
        synthetic = True if flags and all(v in {"true", "1"} for v in flags) else (
            False if flags and all(v in {"false", "0"} for v in flags) else "mixed_or_unknown"
        )

    return {
        "records": rows,
        "columns": int(len(df.columns)),
        "missing_cells": int(df.isna().sum().sum()),
        "exact_duplicate_rows": int(df.duplicated(keep=False).sum()),
        "duplicate_identifier_rows": duplicate_ids,
        "identifier_field": id_field,
        "synthetic_status": synthetic,
        "range_violations": range_violations,
        "fields": fields,
        "policy": "Aggregate profiling only; no imputation, row mutation, or patient-level output.",
    }
