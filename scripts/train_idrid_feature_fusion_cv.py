"""Training-only fundus feature-fusion experiment for IDRiD."""
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from PIL import Image
from skimage.exposure import equalize_adapthist
from skimage.feature import hog, local_binary_pattern
from sklearn.metrics import f1_score, make_scorer
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

ROOT = Path(__file__).resolve().parents[1]
LABELS = ["a_noDR", "b_mildDR", "c_moderateDR", "d_severeDR", "e_proDR"]


def describe_image(path):
    with Image.open(path) as image:
        rgb = np.asarray(image.convert("RGB").resize((96, 96), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    green = rgb[:, :, 1]
    enhanced = equalize_adapthist(green, clip_limit=0.02)
    h = hog(enhanced, orientations=9, pixels_per_cell=(8, 8),
            cells_per_block=(2, 2), block_norm="L2-Hys",
            transform_sqrt=True, feature_vector=True)
    lbp = local_binary_pattern(green, P=16, R=2, method="uniform")
    lbp_hist, _ = np.histogram(lbp, bins=np.arange(0, 20), range=(0, 19), density=True)
    color_hist, stats = [], []
    for channel in range(3):
        values = rgb[:, :, channel]
        hist, _ = np.histogram(values, bins=16, range=(0, 1), density=True)
        color_hist.extend(hist.tolist())
        stats.extend([float(values.mean()), float(values.std())])
    return np.concatenate([h.astype(np.float32), lbp_hist.astype(np.float32),
                           np.asarray(color_hist + stats, dtype=np.float32)])


def main():
    metadata = pd.read_csv(ROOT / "data/processed/idrid_metadata.csv")
    train = metadata.loc[metadata["split"] == "train"].copy()
    if len(train) != 413 or set(train["label"].astype(int).unique()) != set(range(5)):
        raise ValueError("Expected 413 training images and all five grades")
    image_dir = ROOT / "data/raw/idrid/images"
    features, labels, missing = [], [], []
    for row in train.itertuples(index=False):
        path = image_dir / Path(str(row.image_path)).name
        if not path.is_file():
            missing.append(path.name)
            continue
        features.append(describe_image(path))
        labels.append(int(row.label))
    if missing:
        raise FileNotFoundError(f"{len(missing)} missing training images: {missing[:10]}")
    X, y = np.asarray(features, dtype=np.float32), np.asarray(labels, dtype=np.int64)
    cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)
    estimator = Pipeline([("scale", StandardScaler()),
                          ("svc", SVC(class_weight="balanced", cache_size=1000))])
    search = GridSearchCV(
        estimator,
        {"svc__kernel": ["linear", "rbf"], "svc__C": [0.1, 1.0, 10.0],
         "svc__gamma": ["scale", "auto"]},
        scoring=make_scorer(f1_score, average="macro", zero_division=0),
        cv=cv, n_jobs=1, refit=True, error_score="raise", return_train_score=True)
    search.fit(X, y)
    idx = search.best_index_
    fold_scores = [float(search.cv_results_[f"split{k}_test_score"][idx]) for k in range(3)]
    metrics = {
        "dataset": "IDRiD disease-grading",
        "model": "CLAHE green-channel HOG + LBP + RGB histograms/statistics + class-weighted SVC",
        "evaluation_scope": "OFFICIAL TRAIN SPLIT ONLY; official test split was not loaded or evaluated",
        "training_images": int(len(y)),
        "feature_count": int(X.shape[1]),
        "class_distribution": {LABELS[k]: int(np.sum(y == k)) for k in range(5)},
        "selection": {
            "method": "3-fold stratified cross-validation within official training split only",
            "scoring": "macro_f1",
            "best_parameters": search.best_params_,
            "best_cv_macro_f1": float(search.best_score_),
            "fold_macro_f1": fold_scores,
            "std_fold_macro_f1": float(np.std(fold_scores, ddof=1)),
        },
        "limitations": [
            "Research experiment only; not clinically validated or intended for clinical use.",
            "Only 413 training images; minority grade has few samples.",
            "No patient/site identifiers; grouped validation cannot be performed.",
            "No external cohort, calibration, prospective or subgroup fairness validation.",
            "The official test split was intentionally not evaluated in this experiment."
        ]
    }
    out = ROOT / "artifacts/idrid"
    out.mkdir(parents=True, exist_ok=True)
    joblib.dump(search.best_estimator_, out / "idrid_fundus_feature_fusion_svc.joblib")
    (out / "idrid_fundus_feature_fusion_cv.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(metrics, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
