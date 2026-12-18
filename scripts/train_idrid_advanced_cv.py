"""Training-only model selection and one-time exploratory IDRiD holdout audit.

The official holdout has already been inspected by earlier experiments. It is
therefore NOT an independent validation cohort and must never drive tuning.
This script selects candidates using training-only stratified CV, then reports
the official holdout transparently as a previously exposed diagnostic.
Research use only; not a medical device.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image
from skimage.color import rgb2gray
from skimage.exposure import equalize_adapthist
from skimage.feature import hog, local_binary_pattern
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, balanced_accuracy_score, classification_report,
    confusion_matrix, f1_score, mean_absolute_error, mean_squared_error,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC, LinearSVC

ROOT = Path(__file__).resolve().parents[1]
LABELS = [0, 1, 2, 3, 4]
LABEL_NAMES = ["a_noDR", "b_mildDR", "c_moderateDR", "d_severeDR", "e_proDR"]


def extract_features(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        rgb = np.asarray(im.convert("RGB").resize((64, 64), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    gray = rgb2gray(rgb)
    green = rgb[:, :, 1]
    enhanced = equalize_adapthist(green, clip_limit=0.02)
    blocks = []
    for channel in (gray, enhanced):
        blocks.append(hog(channel, orientations=9, pixels_per_cell=(8, 8),
                          cells_per_block=(2, 2), block_norm="L2-Hys",
                          transform_sqrt=True, feature_vector=True).astype(np.float32))
    # LBP expects integer-valued input; quantize the normalized green channel.
    green_uint8 = np.clip(green * 255.0, 0, 255).astype(np.uint8)
    lbp = local_binary_pattern(green_uint8, P=16, R=2, method="uniform")
    lbp_hist, _ = np.histogram(lbp, bins=np.arange(0, 20), range=(0, 19), density=True)
    color_hist, stats = [], []
    for channel in range(3):
        values = rgb[:, :, channel]
        hist, _ = np.histogram(values, bins=16, range=(0, 1), density=True)
        color_hist.extend(hist.astype(np.float32).tolist())
        stats.extend([float(values.mean()), float(values.std())])
    return np.concatenate(blocks + [lbp_hist.astype(np.float32),
                                    np.asarray(color_hist + stats, dtype=np.float32)])


def load_split(frame: pd.DataFrame, image_dir: Path):
    features, labels, hashes = [], [], []
    missing = []
    for row in frame.itertuples(index=False):
        path = image_dir / Path(str(row.image_path)).name
        if not path.is_file():
            missing.append(path.name)
            continue
        raw = path.read_bytes()
        hashes.append(hashlib.sha256(raw).hexdigest())
        features.append(extract_features(path))
        labels.append(int(row.label))
    if missing:
        raise FileNotFoundError(f"{len(missing)} images missing: {missing[:10]}")
    return np.asarray(features, dtype=np.float32), np.asarray(labels, dtype=np.int64), hashes


def main():
    metadata_path = ROOT / "data/processed/idrid_metadata.csv"
    image_dir = ROOT / "data/raw/idrid/images"
    metadata = pd.read_csv(metadata_path)
    if not {"label", "image_path", "split", "is_synthetic"}.issubset(metadata.columns):
        raise ValueError("IDRiD metadata is missing required provenance columns")
    if metadata["is_synthetic"].astype(str).str.lower().isin(["true", "1", "yes"]).any():
        raise ValueError("Synthetic rows are prohibited in this real-image evaluation")
    train = metadata.loc[metadata.split == "train"].copy()
    test = metadata.loc[metadata.split == "test"].copy()
    if len(train) != 413 or len(test) != 103:
        raise ValueError(f"Expected official 413/103 split, received {len(train)}/{len(test)}")
    if set(train.label.astype(int).unique()) != set(LABELS):
        raise ValueError("Training data must contain all five ordered grades")

    X_train, y_train, train_hashes = load_split(train, image_dir)
    X_test, y_test, test_hashes = load_split(test, image_dir)
    overlap = sorted(set(train_hashes) & set(test_hashes))
    if overlap:
        # Emit a non-identifying audit trail before stopping. Never silently
        # deduplicate or move an image across the official split.
        train_audit = train[["source_record_id", "image_path", "label", "split"]].copy()
        test_audit = test[["source_record_id", "image_path", "label", "split"]].copy()
        train_audit["sha256"] = train_hashes
        test_audit["sha256"] = test_hashes
        audit = pd.concat([
            train_audit[train_audit["sha256"].isin(overlap)],
            test_audit[test_audit["sha256"].isin(overlap)],
        ], ignore_index=True)
        audit_dir = ROOT / "artifacts/idrid"
        audit_dir.mkdir(parents=True, exist_ok=True)
        audit.to_csv(audit_dir / "train_test_duplicate_image_audit.csv", index=False)
        summary = {
            "exact_duplicate_hashes": len(overlap),
            "affected_records": int(len(audit)),
            "audit_file": "artifacts/idrid/train_test_duplicate_image_audit.csv",
            "policy": "STOP: no silent deduplication, relabelling, or split reassignment",
        }
        (audit_dir / "train_test_duplicate_image_audit.json").write_text(
            json.dumps(summary, indent=2), encoding="utf-8")
        raise ValueError(
            f"Exact image duplicates detected across train/test: {len(overlap)}; "
            "non-identifying audit written to artifacts/idrid/train_test_duplicate_image_audit.csv"
        )
    if not np.isfinite(X_train).all() or not np.isfinite(X_test).all():
        raise ValueError("Non-finite image features detected")
    if float(np.mean(np.std(X_train, axis=0))) == 0.0:
        raise ValueError("Feature extraction produced no variation")

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=20261218)
    candidates = {
        "hog_lbp_svc": (
            Pipeline([("scale", StandardScaler()), ("model", SVC(class_weight="balanced"))]),
            {"model__kernel": ["linear", "rbf"], "model__C": [0.1, 1],
             "model__gamma": ["scale"]},
        ),
        "hog_lbp_linear_svc": (
            Pipeline([("scale", StandardScaler()), ("model", LinearSVC(
                class_weight="balanced", dual="auto", max_iter=20000, random_state=42))]),
            {"model__C": [0.01, 0.1]},
        ),
        "extra_trees": (
            ExtraTreesClassifier(n_estimators=150, class_weight="balanced",
                                 random_state=42, n_jobs=-1),
            {"max_features": ["sqrt"], "min_samples_leaf": [2, 4]},
        ),
        "random_forest": (
            RandomForestClassifier(n_estimators=150, class_weight="balanced_subsample",
                                   random_state=42, n_jobs=-1),
            {"max_features": ["sqrt"], "min_samples_leaf": [2, 4]},
        ),
        "logistic_regression": (
            Pipeline([("scale", StandardScaler()), ("model", LogisticRegression(
                max_iter=5000, class_weight="balanced", random_state=42))]),
            {"model__C": [0.1, 1]},
        ),
    }

    results = {}
    fitted = {}
    for name, (estimator, params) in candidates.items():
        search = GridSearchCV(estimator, params, scoring="f1_macro", cv=cv,
                              n_jobs=1, refit=True, error_score="raise",
                              return_train_score=True)
        search.fit(X_train, y_train)
        i = int(search.best_index_)
        fold_scores = [float(search.cv_results_[f"split{k}_test_score"][i]) for k in range(cv.n_splits)]
        results[name] = {
            "cv_folds": cv.n_splits,
            "cv_macro_f1_mean": float(search.best_score_),
            "cv_macro_f1_std": float(np.std(fold_scores, ddof=1)),
            "fold_macro_f1": fold_scores,
            "best_parameters": search.best_params_,
        }
        fitted[name] = search.best_estimator_

    # Selection is based ONLY on training CV. The previously exposed official
    # holdout is not used to select parameters or choose among candidate models.
    selected_name = max(results, key=lambda n: results[n]["cv_macro_f1_mean"])
    selected = fitted[selected_name]
    pred = selected.predict(X_test)
    agreement = {}
    for name, model in fitted.items():
        other = model.predict(X_test)
        agreement[name] = {
            "prediction_agreement_with_selected": float(np.mean(other == pred)),
            "unique_predicted_classes": sorted(int(x) for x in np.unique(other)),
        }

    output = {
        "dataset": "IDRiD public disease-grading image set",
        "data_provenance": {
            "metadata_file": "data/processed/idrid_metadata.csv",
            "real_images_train": int(len(y_train)),
            "real_images_test": int(len(y_test)),
            "synthetic_rows_included": False,
            "train_test_exact_image_hash_overlap": len(overlap),
            "feature_count": int(X_train.shape[1]),
            "train_label_counts": {LABEL_NAMES[k]: int(np.sum(y_train == k)) for k in LABELS},
            "test_label_counts": {LABEL_NAMES[k]: int(np.sum(y_test == k)) for k in LABELS},
        },
        "selection_protocol": "5-fold stratified CV on the official training split only; official holdout was not used for model selection",
        "candidate_cv_results": results,
        "selected_model_by_training_cv_only": selected_name,
        "previously_exposed_holdout": {
            "warning": "The official 103-image holdout was inspected by earlier experiments. This is a diagnostic comparison, NOT independent external validation, and must not be used for further tuning.",
            "accuracy": float(accuracy_score(y_test, pred)),
            "balanced_accuracy": float(balanced_accuracy_score(y_test, pred)),
            "macro_f1": float(f1_score(y_test, pred, average="macro", zero_division=0)),
            "ordinal_mae": float(mean_absolute_error(y_test, pred)),
            "ordinal_rmse": float(mean_squared_error(y_test, pred) ** 0.5),
            "ordinal_metric_interpretation": "Secondary ordinal-grade error; assumes adjacent grades are equally spaced and is not a clinical utility measure.",
            "confusion_matrix": confusion_matrix(y_test, pred, labels=LABELS).tolist(),
            "classification_report": classification_report(
                y_test, pred, labels=LABELS, target_names=LABEL_NAMES,
                output_dict=True, zero_division=0),
            "prediction_counts": {LABEL_NAMES[k]: int(np.sum(pred == k)) for k in LABELS},
            "candidate_prediction_diagnostics": agreement,
        },
        "limitations": [
            "Research use only; not clinically validated and not for clinical use.",
            "The official holdout has prior exposure and is not an independent validation cohort.",
            "No patient/site identifiers are available for grouped validation.",
            "External cohort validation, calibration, prospective testing and subgroup analysis remain outstanding.",
            "Small and imbalanced dataset, especially the mild-DR class.",
            "Ordinal MAE/RMSE are secondary only and assume equally spaced grades; they are not clinical utility measures.",
        ],
    }
    out = ROOT / "artifacts/idrid"
    out.mkdir(parents=True, exist_ok=True)
    import joblib
    joblib.dump(selected, out / "idrid_selected_training_cv_model.joblib")
    (out / "idrid_advanced_cv_metrics.json").write_text(
        json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(output, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
