"""Reproducible, research-only benchmark for OphthaBridge tabular models.

Random holdout scores are diagnostics, never independent or clinical validation.
Patient/site GroupKFold is reported only when complete grouping identifiers exist.
"""
import argparse
import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    matthews_corrcoef,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GroupKFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def finite_mean(values):
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    return float(np.mean(values)) if values.size else None


def build_models():
    models = {
        "LogisticRegression": LogisticRegression(
            max_iter=3000, class_weight="balanced", C=0.5,
            solver="liblinear", random_state=42,
        ),
        "RandomForest": RandomForestClassifier(
            n_estimators=500, max_depth=None, min_samples_leaf=2,
            max_features="sqrt", class_weight="balanced_subsample",
            random_state=42, n_jobs=-1,
        ),
        "ExtraTrees": ExtraTreesClassifier(
            n_estimators=500, min_samples_leaf=2, max_features="sqrt",
            class_weight="balanced", random_state=42, n_jobs=-1,
        ),
    }
    try:
        from xgboost import XGBClassifier
        models["XGBoost"] = XGBClassifier(
            n_estimators=400, max_depth=3, learning_rate=0.03,
            min_child_weight=2, subsample=0.85, colsample_bytree=0.85,
            reg_lambda=2.0, reg_alpha=0.05, eval_metric="logloss",
            random_state=42, n_jobs=4,
        )
    except ImportError:
        print("XGBoost not installed; skipping optional XGBoost candidate.", file=sys.stderr)
    return models


def select_research_candidate(validation):
    """Select a research-only candidate using patient-grouped CV AUROC."""
    patient = validation.get("patient_level", {})
    if patient.get("status") != "AVAILABLE":
        return {
            "status": "NOT_SELECTED",
            "reason": "Patient-grouped validation is unavailable; random or site-only results cannot substitute.",
            "clinical_use": False,
        }
    scores = patient.get("scores", {})
    eligible = [
        (name, values.get("roc_auc"))
        for name, values in scores.items()
        if isinstance(values, dict)
        and isinstance(values.get("roc_auc"), (int, float))
        and np.isfinite(values["roc_auc"])
    ]
    if not eligible:
        return {
            "status": "NOT_SELECTED",
            "reason": "No candidate has a finite patient-grouped AUROC.",
            "clinical_use": False,
        }
    name, score = max(eligible, key=lambda item: item[1])
    return {
        "status": "RESEARCH_CANDIDATE_ONLY",
        "model": name,
        "selection_metric": "mean patient-grouped GroupKFold AUROC",
        "selection_score": float(score),
        "eligible_candidates": len(eligible),
        "clinical_use": False,
        "warning": "Selection on synthetic or internal data is not clinical validation or deployment authorization.",
    }


def evaluate_probabilities(y_true, probabilities):
    predictions = (probabilities >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, predictions, labels=[0, 1]).ravel()
    return {
        "AUROC": float(roc_auc_score(y_true, probabilities)),
        "AUPRC": float(average_precision_score(y_true, probabilities)),
        "accuracy_at_0_5": float(accuracy_score(y_true, predictions)),
        "balanced_accuracy_at_0_5": float(balanced_accuracy_score(y_true, predictions)),
        "precision_at_0_5": float(precision_score(y_true, predictions, zero_division=0)),
        "sensitivity_at_0_5": float(recall_score(y_true, predictions, zero_division=0)),
        "specificity_at_0_5": float(tn / (tn + fp)) if (tn + fp) else None,
        "f1_at_0_5": float(f1_score(y_true, predictions, zero_division=0)),
        "matthews_correlation_at_0_5": float(matthews_corrcoef(y_true, predictions)),
        "brier_score": float(brier_score_loss(y_true, probabilities)),
        "confusion_matrix_labels_0_1": [[int(tn), int(fp)], [int(fn), int(tp)]],
        "decision_threshold": 0.5,
    }


parser = argparse.ArgumentParser()
parser.add_argument("--input", default="data/processed/synthetic_cohort.csv")
parser.add_argument("--target", default="diagnosis_code")
parser.add_argument("--patient-col", default="patient_id")
parser.add_argument("--site-col", default="site_id")
args = parser.parse_args()

dataset_path = Path(args.input)
if not dataset_path.is_file():
    raise SystemExit(f"Dataset not found: {dataset_path}")
df = pd.read_csv(dataset_path)
if args.target not in df.columns:
    raise SystemExit(f"Target column not found: {args.target}")

y = (df[args.target].astype(str) == "DME").astype(int)
if y.nunique() != 2 or y.value_counts().min() < 5:
    raise SystemExit("Insufficient binary class support (minimum 5 per class required).")

drop_columns = [args.target, "record_id", "is_synthetic", args.patient_col, args.site_col]
X = df.drop(columns=drop_columns, errors="ignore")
if X.empty:
    raise SystemExit("No feature columns remain after excluding identifiers and target.")
categorical = X.select_dtypes(include=["object", "bool", "category"]).columns.tolist()
numeric = X.select_dtypes(exclude=["object", "bool", "category"]).columns.tolist()
transformers = []
if numeric:
    transformers.append(("numeric", Pipeline([
        ("impute", SimpleImputer(strategy="median", add_indicator=True)),
        ("scale", StandardScaler()),
    ]), numeric))
if categorical:
    transformers.append(("categorical", Pipeline([
        ("impute", SimpleImputer(strategy="most_frequent")),
        ("one_hot", OneHotEncoder(handle_unknown="ignore")),
    ]), categorical))
preprocessor = ColumnTransformer(transformers, remainder="drop")
models = build_models()

dataset_sha256 = hashlib.sha256(dataset_path.read_bytes()).hexdigest()
try:
    code_commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
    ).strip()
except Exception:
    code_commit = "unavailable"

synthetic_confirmed = (
    "is_synthetic" in df.columns
    and len(df) > 0
    and df["is_synthetic"].notna().all()
    and df["is_synthetic"].astype(str).str.lower().isin(["true", "1"]).all()
)
evidence_tier = "synthetic_only" if synthetic_confirmed else "unverified_dataset"
result = {
    "input": str(dataset_path),
    "task": "binary classification: DME vs non-DME (all other diagnosis_code values)",
    "positive_class": "DME",
    "negative_class": "non-DME",
    "rows": int(len(df)),
    "class_counts": {str(k): int(v) for k, v in y.value_counts().sort_index().items()},
    "models": {},
    "validation": {},
    "provenance": {
        "dataset_sha256": dataset_sha256,
        "code_commit": code_commit,
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "synthetic_dataset_confirmed": bool(synthetic_confirmed),
        "task_definition": "DME vs non-DME; diagnosis_code values other than DME are grouped as negative",
        "evidence_tier": evidence_tier,
        "metric_interpretation": (
            "Development diagnostics only; random holdout and internal CV are not "
            "independent clinical or external validation."
        ),
    },
}

# Grouped cross-validation is the preferred internal estimate when reliable IDs exist.
for mode, column in [("patient_level", args.patient_col), ("site_level", args.site_col)]:
    if column not in df.columns or df[column].isna().any() or df[column].nunique() < 2:
        result["validation"][mode] = {
            "status": "NOT_AVAILABLE",
            "reason": "Complete, reliable grouping identifiers are absent; random split is not a substitute.",
        }
        continue
    groups = df[column]
    splitter = GroupKFold(n_splits=min(5, int(groups.nunique())))
    mode_result = {"status": "AVAILABLE", "groups": int(groups.nunique()), "scores": {}}
    for name, estimator in models.items():
        pipeline = Pipeline([("preprocess", clone(preprocessor)), ("model", clone(estimator))])
        try:
            scores = cross_validate(
                pipeline, X, y, groups=groups, cv=splitter,
                scoring=["roc_auc", "average_precision", "balanced_accuracy", "f1"],
                error_score=np.nan, n_jobs=1,
            )
            mode_result["scores"][name] = {
                metric: finite_mean(scores[f"test_{metric}"])
                for metric in ["roc_auc", "average_precision", "balanced_accuracy", "f1"]
            }
            mode_result["scores"][name]["fold_count"] = int(len(scores["test_roc_auc"]))
        except Exception as exc:
            mode_result["scores"][name] = {"error": f"{type(exc).__name__}: {exc}"}
    result["validation"][mode] = mode_result

# Kept explicitly diagnostic; no patient/site grouping is inferred from row order.
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.25, random_state=42, stratify=y
)
for name, estimator in models.items():
    pipeline = Pipeline([("preprocess", clone(preprocessor)), ("model", clone(estimator))])
    pipeline.fit(X_train, y_train)
    probabilities = pipeline.predict_proba(X_test)[:, 1]
    result["models"][name] = {
        "diagnostic_random_split_metrics": evaluate_probabilities(y_test, probabilities),
        "evidence_tier": evidence_tier,
        "not_clinical_validation": True,
        "model_configuration": estimator.get_params(deep=False),
    }

result["model_selection"] = select_research_candidate(result["validation"])\n\noutput_dir = Path("artifacts")
output_dir.mkdir(exist_ok=True)
(output_dir / "model_comparison.json").write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
manifest = {
    "run_type": "model_benchmark",
    "provenance": result["provenance"],
    "model_names": list(result["models"]),
    "validation_modes": {key: value["status"] for key, value in result["validation"].items()},\n    "model_selection": result["model_selection"],
    "report_file": "model_comparison.json",
    "clinical_use": False,
}
(output_dir / "model_run_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
print(json.dumps(result, indent=2, default=str))
