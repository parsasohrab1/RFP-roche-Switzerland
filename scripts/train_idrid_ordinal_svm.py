"""Training-only ordinal HOG + LinearSVC comparison for IDRiD."""
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from PIL import Image
from skimage.color import rgb2gray
from skimage.feature import hog
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.metrics import accuracy_score, balanced_accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC

ROOT = Path(__file__).resolve().parents[1]
LABELS = ["a_noDR", "b_mildDR", "c_moderateDR", "d_severeDR", "e_proDR"]

def load_features(frame, image_dir):
    x, y = [], []
    missing = []
    for row in frame.itertuples(index=False):
        path = image_dir / Path(str(row.image_path)).name
        if not path.is_file():
            missing.append(path.name)
            continue
        with Image.open(path) as image:
            rgb = np.asarray(image.convert("RGB").resize((64, 64), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
        x.append(hog(rgb2gray(rgb), orientations=9, pixels_per_cell=(8, 8),
                     cells_per_block=(2, 2), block_norm="L2-Hys",
                     transform_sqrt=True, feature_vector=True))
        y.append(int(row.label))
    if missing:
        raise FileNotFoundError(f"Missing images: {missing[:10]}")
    return np.asarray(x, dtype=np.float32), np.asarray(y, dtype=np.int64)

class OrdinalLinearSVC(ClassifierMixin, BaseEstimator):
    """Four cumulative binary boundaries preserve the ordered grade structure."""
    def __init__(self, C=0.01, max_iter=10000, random_state=42):
        self.C = C
        self.max_iter = max_iter
        self.random_state = random_state

    def fit(self, X, y):
        y = np.asarray(y, dtype=np.int64)
        self.classes_ = np.unique(y)
        if not np.array_equal(self.classes_, np.arange(5)):
            raise ValueError("All five ordered grades must be present in training data")
        self.models_ = []
        for threshold in range(4):
            binary = (y > threshold).astype(np.int64)
            model = make_pipeline(
                StandardScaler(),
                LinearSVC(C=self.C, class_weight="balanced", dual="auto",
                          max_iter=self.max_iter, random_state=self.random_state),
            )
            model.fit(X, binary)
            self.models_.append(model)
        return self

    def decision_function(self, X):
        scores = np.column_stack([m.decision_function(X) for m in self.models_])
        return np.minimum.accumulate(scores, axis=1)

    def predict(self, X):
        return np.sum(self.decision_function(X) > 0, axis=1).astype(np.int64)

def pixel_features(frame, image_dir, size=64):
    features = []
    for row in frame.itertuples(index=False):
        path = image_dir / Path(str(row.image_path)).name
        if not path.is_file():
            raise FileNotFoundError(path)
        with Image.open(path) as image:
            rgb = np.asarray(image.convert("RGB").resize((size, size), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
        features.append(rgb.reshape(-1))
    return np.asarray(features, dtype=np.float32)


def main():
    metadata = pd.read_csv(ROOT / "data/processed/idrid_metadata.csv")
    image_dir = ROOT / "data/raw/idrid/images"
    train = metadata.loc[metadata.split == "train"]
    test = metadata.loc[metadata.split == "test"]
    if len(train) != 413 or len(test) != 103:
        raise ValueError(f"Unexpected official split: {len(train)} / {len(test)}")
    X_train, y_train = load_features(train, image_dir)
    X_test, y_test = load_features(test, image_dir)
    search = GridSearchCV(
        OrdinalLinearSVC(), {"C": [0.001, 0.01, 0.1, 1.0]},
        scoring="f1_macro",
        cv=StratifiedKFold(n_splits=3, shuffle=True, random_state=42),
        n_jobs=1, refit=True, error_score="raise",
    )
    search.fit(X_train, y_train)
    pred = search.predict(X_test)
    baseline_path = ROOT / "artifacts/idrid/idrid_logistic_baseline.joblib"
    comparison = {"available": False}
    if baseline_path.is_file():
        baseline = joblib.load(baseline_path)
        pixel_pred = baseline.predict(pixel_features(test, image_dir))
        comparison = {
            "available": True,
            "prediction_agreement": float(np.mean(pred == pixel_pred)),
            "identical_predictions": bool(np.array_equal(pred, pixel_pred)),
        }
    metrics = {
        "dataset": "IDRiD disease-grading",
        "model": "HOG + cumulative-threshold ordinal LinearSVC",
        "selection": {
            "method": "3-fold stratified cross-validation on training split only",
            "best_parameters": search.best_params_,
            "best_cv_macro_f1": float(search.best_score_),
        },
        "official_split": {"train": len(train), "test": len(test)},
        "comparison_to_pixel_baseline": comparison,
        "metrics": {
            "accuracy": float(accuracy_score(y_test, pred)),
            "balanced_accuracy": float(balanced_accuracy_score(y_test, pred)),
            "macro_f1": float(f1_score(y_test, pred, average="macro")),
            "confusion_matrix": confusion_matrix(y_test, pred, labels=list(range(5))).tolist(),
            "classification_report": classification_report(
                y_test, pred, labels=list(range(5)), target_names=LABELS,
                output_dict=True, zero_division=0,
            ),
        },
        "limitations": [
            "Research experiment only; not clinically validated or intended for clinical use.",
            "Small imbalanced public dataset; patient/site identifiers unavailable.",
            "No external cohort, calibration, prospective or subgroup fairness validation.",
            "Hyperparameters selected on training split only; official holdout evaluated once.",
        ],
    }
    out = ROOT / "artifacts/idrid"
    out.mkdir(parents=True, exist_ok=True)
    joblib.dump(search.best_estimator_, out / "idrid_hog_ordinal_svm.joblib")
    (out / "idrid_ordinal_svm_metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(metrics, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
