"""HOG + linear-SVM comparison model for IDRiD official split.

Hyperparameters are selected on the training split only; the official holdout
is evaluated once after model selection. Research use only.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image
from skimage.color import rgb2gray
from skimage.feature import hog
from sklearn.metrics import (
    accuracy_score, balanced_accuracy_score, classification_report,
    confusion_matrix, f1_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC
import joblib

ROOT = Path(__file__).resolve().parents[1]
LABEL_NAMES = {
    0: "a_noDR", 1: "b_mildDR", 2: "c_moderateDR",
    3: "d_severeDR", 4: "e_proDR",
}


def image_features(frame, image_dir, size=64):
    features, labels, missing = [], [], []
    for row in frame.itertuples(index=False):
        name = Path(str(row.image_path)).name
        path = image_dir / name
        if not path.is_file():
            missing.append(name)
            continue
        with Image.open(path) as image:
            image = image.convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
            rgb = np.asarray(image, dtype=np.float32) / 255.0
        gray = rgb2gray(rgb)
        vector = hog(
            gray, orientations=9, pixels_per_cell=(8, 8),
            cells_per_block=(2, 2), block_norm="L2-Hys",
            transform_sqrt=True, feature_vector=True,
        )
        features.append(vector)
        labels.append(int(row.label))
    if missing:
        raise FileNotFoundError(f"{len(missing)} images missing: {missing[:10]}")
    return np.asarray(features, dtype=np.float32), np.asarray(labels, dtype=np.int64)


def pixel_features(frame, image_dir, size=64):
    """Build the same flattened RGB representation used by the pixel baseline."""
    features = []
    for row in frame.itertuples(index=False):
        path = image_dir / Path(str(row.image_path)).name
        if not path.is_file():
            raise FileNotFoundError(path)
        with Image.open(path) as image:
            image = image.convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
            features.append((np.asarray(image, dtype=np.float32) / 255.0).reshape(-1))
    return np.asarray(features, dtype=np.float32)


def main():
    metadata = pd.read_csv(ROOT / "data/processed/idrid_metadata.csv")
    image_dir = ROOT / "data/raw/idrid/images"
    train = metadata.loc[metadata["split"] == "train"]
    test = metadata.loc[metadata["split"] == "test"]
    if len(train) != 413 or len(test) != 103:
        raise ValueError(f"Unexpected official split sizes: {len(train)} / {len(test)}")

    X_train, y_train = image_features(train, image_dir)
    X_test, y_test = image_features(test, image_dir)
    if set(np.unique(y_train)) != set(LABEL_NAMES):
        raise ValueError("Training split must contain all five grading classes")

    estimator = Pipeline([
        ("scale", StandardScaler()),
        ("svm", LinearSVC(class_weight="balanced", dual="auto", max_iter=10000, random_state=42)),
    ])
    cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)
    search = GridSearchCV(
        estimator,
        {"svm__C": [0.01, 0.1, 1, 10]},
        scoring="f1_macro",
        cv=cv,
        n_jobs=1,
        refit=True,
        error_score="raise",
    )
    search.fit(X_train, y_train)
    predictions = search.predict(X_test)
    baseline_path = ROOT / "artifacts/idrid/idrid_logistic_baseline.joblib"
    baseline_comparison = {"available": False}
    if baseline_path.is_file():
        pixel_model = joblib.load(baseline_path)
        pixel_predictions = pixel_model.predict(pixel_features(test, image_dir))
        baseline_comparison = {
            "available": True,
            "prediction_agreement": float(np.mean(predictions == pixel_predictions)),
            "identical_predictions": bool(np.array_equal(predictions, pixel_predictions)),
        }
    metrics = {
        "dataset": "IDRiD disease-grading",
        "model": "HOG (64x64 grayscale) + StandardScaler + class-weighted LinearSVC",
        "selection": {
            "method": "3-fold stratified cross-validation on training split only",
            "scoring": "macro_f1",
            "best_parameters": search.best_params_,
            "best_cv_macro_f1": float(search.best_score_),
        },
        "official_split": {"train": len(train), "test": len(test)},
        "images_loaded": {"train": len(X_train), "test": len(X_test)},
        "comparison_to_pixel_baseline": baseline_comparison,
        "metrics": {
            "accuracy": float(accuracy_score(y_test, predictions)),
            "balanced_accuracy": float(balanced_accuracy_score(y_test, predictions)),
            "macro_f1": float(f1_score(y_test, predictions, average="macro")),
            "confusion_matrix": confusion_matrix(y_test, predictions, labels=list(LABEL_NAMES)).tolist(),
            "classification_report": classification_report(
                y_test, predictions, labels=list(LABEL_NAMES),
                target_names=[LABEL_NAMES[i] for i in LABEL_NAMES],
                output_dict=True, zero_division=0,
            ),
        },
        "patient_or_site_level_validation": "NOT_AVAILABLE: identifiers absent from source metadata",
        "limitations": [
            "Research experiment only; not clinically validated or intended for clinical use.",
            "Small public dataset with imbalanced classes.",
            "No patient/site identifiers; grouped validation cannot be performed.",
            "No external cohort validation, calibration, prospective testing or subgroup fairness analysis.",
            "Hyperparameter selection uses training data only; the official holdout is not used for tuning.",
        ],
    }
    output = ROOT / "artifacts/idrid"
    output.mkdir(parents=True, exist_ok=True)
    joblib.dump(search.best_estimator_, output / "idrid_hog_linear_svm.joblib")
    (output / "idrid_hog_svm_metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(metrics, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
