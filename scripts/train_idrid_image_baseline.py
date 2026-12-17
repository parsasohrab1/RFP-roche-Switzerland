"""Exploratory image-only IDRiD DR grading baseline using the official split.

This is research code, not a medical device or clinical decision tool.
"""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
LABEL_NAMES = {
    0: "a_noDR",
    1: "b_mildDR",
    2: "c_moderateDR",
    3: "d_severeDR",
    4: "e_proDR",
}


def load_images(frame, image_dir, size):
    features, labels, missing = [], [], []
    for row in frame.itertuples(index=False):
        image_name = Path(str(row.image_path)).name
        image_path = image_dir / image_name
        if not image_path.is_file():
            missing.append(image_name)
            continue
        with Image.open(image_path) as image:
            image = image.convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
            array = np.asarray(image, dtype=np.float32) / 255.0
        features.append(array.reshape(-1))
        labels.append(int(row.label))
    if missing:
        raise FileNotFoundError(
            f"{len(missing)} images missing; first missing files: {missing[:10]}"
        )
    return np.asarray(features, dtype=np.float32), np.asarray(labels, dtype=np.int64)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--metadata", default="data/processed/idrid_metadata.csv")
    parser.add_argument("--image-dir", default="data/raw/idrid/images")
    parser.add_argument("--size", type=int, default=64)
    args = parser.parse_args()

    metadata_path = ROOT / args.metadata
    image_dir = ROOT / args.image_dir
    metadata = pd.read_csv(metadata_path)
    if set(metadata["split"].unique()) != {"train", "test"}:
        raise ValueError("Expected the official train and test splits only")
    train = metadata.loc[metadata["split"] == "train"].copy()
    test = metadata.loc[metadata["split"] == "test"].copy()
    if len(train) != 413 or len(test) != 103:
        raise ValueError(f"Unexpected split sizes: train={len(train)}, test={len(test)}")

    X_train, y_train = load_images(train, image_dir, args.size)
    X_test, y_test = load_images(test, image_dir, args.size)
    if set(np.unique(y_train)) != set(LABEL_NAMES):
        raise ValueError("Training split does not contain all five expected grades")

    model = Pipeline([
        ("scale", StandardScaler()),
        ("classifier", LogisticRegression(
            max_iter=3000, class_weight="balanced", solver="lbfgs", random_state=42
        )),
    ])
    model.fit(X_train, y_train)
    predictions = model.predict(X_test)
    metrics = {
        "dataset": "IDRiD disease-grading",
        "task": "five-class diabetic-retinopathy severity grading",
        "input_modality": "RGB fundus image resized to 64x64 and flattened",
        "official_split": {"train": len(train), "test": len(test)},
        "images_loaded": {"train": len(X_train), "test": len(X_test)},
        "patient_or_site_level_validation": "NOT_AVAILABLE: identifiers absent from source metadata",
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
        "limitations": [
            "Exploratory baseline only; no clinical validation or intended clinical use.",
            "Small public dataset; no patient/site identifiers for grouped validation.",
            "No external cohort validation, calibration, prospective testing or subgroup fairness analysis.",
            "Simple flattened-pixel features; results are not state-of-the-art claims.",
        ],
        "model": "StandardScaler + class-weighted multinomial LogisticRegression",
    }
    artifact_dir = ROOT / "artifacts" / "idrid"
    artifact_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, artifact_dir / "idrid_logistic_baseline.joblib")
    (artifact_dir / "idrid_baseline_metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(metrics, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
