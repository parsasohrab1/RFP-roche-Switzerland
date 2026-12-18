"""Improved IDRiD grading baseline: fundus-aware multi-scale features + CV model search.

All feature extraction is deterministic and label-blind. Hyperparameter/model selection
uses only the official training partition. The official test partition is diagnostic
only because it was exposed in prior experiments.
"""
from __future__ import annotations
import hashlib, json
from pathlib import Path
import numpy as np
import pandas as pd
from PIL import Image
from skimage.color import rgb2gray, rgb2hsv
from skimage.exposure import equalize_adapthist
from skimage.feature import hog, local_binary_pattern
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, classification_report,
    confusion_matrix, f1_score, mean_absolute_error, mean_squared_error)
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC, LinearSVC

ROOT=Path(__file__).resolve().parents[1]
LABELS=[0,1,2,3,4]
NAMES=["a_noDR","b_mildDR","c_moderateDR","d_severeDR","e_proDR"]

def read_fundus(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        rgb=np.asarray(im.convert("RGB"),dtype=np.uint8)
    # Remove black camera border without assuming a fixed image resolution.
    mask=np.max(rgb,axis=2)>12
    ys,xs=np.where(mask)
    if len(xs)>0:
        x0,x1=max(0,xs.min()-4),min(rgb.shape[1],xs.max()+5)
        y0,y1=max(0,ys.min()-4),min(rgb.shape[0],ys.max()+5)
        rgb=rgb[y0:y1,x0:x1]
    return np.asarray(Image.fromarray(rgb).resize((128,128),Image.Resampling.LANCZOS),dtype=np.float32)/255.0

def features(path: Path) -> np.ndarray:
    rgb=read_fundus(path)
    gray=rgb2gray(rgb)
    green=rgb[:,:,1]
    enhanced=equalize_adapthist(green,clip_limit=0.015)
    out=[]
    # Multi-scale edge/texture descriptors retain more micro-lesion detail than 64px-only HOG.
    for channel in (gray,green,enhanced):
        out.append(hog(channel,orientations=9,pixels_per_cell=(8,8),
            cells_per_block=(2,2),block_norm="L2-Hys",
            transform_sqrt=True,feature_vector=True).astype(np.float32))
    # Local texture histogram from green channel.
    q=np.clip(green*255,0,255).astype(np.uint8)
    lbp=local_binary_pattern(q,P=16,R=2,method="uniform")
    hist,_=np.histogram(lbp,bins=np.arange(0,20),range=(0,19),density=True)
    out.append(hist.astype(np.float32))
    # Color distribution and illumination statistics.
    hsv=rgb2hsv(rgb)
    for channel in range(3):
        h,_=np.histogram(hsv[:,:,channel],bins=16,range=(0,1),density=True)
        out.append(h.astype(np.float32))
    for channel in (green,enhanced,gray):
        out.append(np.asarray([np.mean(channel),np.std(channel),
            *np.quantile(channel,[.05,.25,.5,.75,.95])],dtype=np.float32))
    return np.concatenate(out).astype(np.float32)

def load(frame,image_dir):
    X=[]; y=[]; hashes=[]
    for row in frame.itertuples(index=False):
        p=image_dir/Path(str(row.image_path)).name
        if not p.is_file(): raise FileNotFoundError(p)
        raw=p.read_bytes(); hashes.append(hashlib.sha256(raw).hexdigest())
        X.append(features(p)); y.append(int(row.label))
    return np.asarray(X,dtype=np.float32),np.asarray(y,dtype=np.int64),hashes

def main():
    meta=pd.read_csv(ROOT/"data/processed/idrid_metadata.csv")
    if not {"label","image_path","split","is_synthetic"}.issubset(meta.columns):
        raise ValueError("Missing required provenance columns")
    if meta.is_synthetic.astype(str).str.lower().isin(["true","1","yes"]).any():
        raise ValueError("Synthetic records are forbidden in real-image evaluation")
    tr=meta[meta.split=="train"].copy(); te=meta[meta.split=="test"].copy()
    if (len(tr),len(te))!=(413,103): raise ValueError(f"Expected 413/103, got {len(tr)}/{len(te)}")
    if set(tr.label.astype(int).unique())!=set(LABELS): raise ValueError("Training split lacks one or more grades")
    image_dir=ROOT/"data/raw/idrid/images"
    X,y,ht=load(tr,image_dir); Xt,yt,hv=load(te,image_dir)
    overlap=set(ht)&set(hv)
    if overlap: raise ValueError(f"Exact cross-split duplicate image hashes: {len(overlap)}")
    if not np.isfinite(X).all() or not np.isfinite(Xt).all(): raise ValueError("Non-finite features")

    cv=StratifiedKFold(n_splits=5,shuffle=True,random_state=20261218)
    candidates={
      "rbf_svc":(Pipeline([("scale",StandardScaler()),("model",SVC(class_weight="balanced"))]),
                 {"model__C":[0.3,1,3,10],"model__gamma":["scale",0.001]}),
      "linear_svc":(Pipeline([("scale",StandardScaler()),("model",LinearSVC(
                    class_weight="balanced",dual="auto",max_iter=30000,random_state=42))]),
                    {"model__C":[0.01,0.1,1]}),
      "extra_trees":(ExtraTreesClassifier(n_estimators=300,class_weight="balanced",
                    random_state=42,n_jobs=-1),
                    {"max_features":["sqrt",0.5],"min_samples_leaf":[1,2,4]}),
      "random_forest":(RandomForestClassifier(n_estimators=300,class_weight="balanced_subsample",
                    random_state=42,n_jobs=-1),
                    {"max_features":["sqrt",0.5],"min_samples_leaf":[1,2,4]}),
      "logistic":(Pipeline([("scale",StandardScaler()),("model",LogisticRegression(
                    max_iter=8000,class_weight="balanced",random_state=42))]),
                    {"model__C":[0.03,0.1,0.3,1,3]}),
    }
    scores={}; fitted={}
    for name,(est,grid) in candidates.items():
        gs=GridSearchCV(est,grid,scoring="f1_macro",cv=cv,n_jobs=1,
                        refit=True,error_score="raise",return_train_score=True)
        gs.fit(X,y); idx=int(gs.best_index_)
        folds=[float(gs.cv_results_[f"split{k}_test_score"][idx]) for k in range(5)]
        scores[name]={"cv_macro_f1_mean":float(gs.best_score_),
          "cv_macro_f1_sd":float(np.std(folds,ddof=1)),"fold_macro_f1":folds,
          "best_params":gs.best_params_}
        fitted[name]=gs.best_estimator_
    selected_name=max(scores,key=lambda k:scores[k]["cv_macro_f1_mean"])
    selected=fitted[selected_name]; pred=selected.predict(Xt)
    report={
      "dataset":"IDRiD Disease Grading","model_version":"v2_fundus_multiscale",
      "data":{"train_images":len(y),"diagnostic_test_images":len(yt),
        "feature_count":int(X.shape[1]),"cross_split_exact_hash_overlap":len(overlap),
        "train_class_counts":{NAMES[k]:int(np.sum(y==k)) for k in LABELS},
        "test_class_counts":{NAMES[k]:int(np.sum(yt==k)) for k in LABELS}},
      "selection":"5-fold stratified CV on training partition only; macro-F1",
      "candidate_cv":scores,"selected_by_training_cv":selected_name,
      "previously_exposed_test_diagnostic":{
        "warning":"Not independent validation; test partition was inspected in earlier experiments.",
        "accuracy":float(accuracy_score(yt,pred)),
        "balanced_accuracy":float(balanced_accuracy_score(yt,pred)),
        "macro_f1":float(f1_score(yt,pred,average="macro",zero_division=0)),
        "ordinal_mae":float(mean_absolute_error(yt,pred)),
        "ordinal_rmse":float(mean_squared_error(yt,pred)**0.5),
        "confusion_matrix":confusion_matrix(yt,pred,labels=LABELS).tolist(),
        "classification_report":classification_report(yt,pred,labels=LABELS,
            target_names=NAMES,output_dict=True,zero_division=0),
        "prediction_counts":{NAMES[k]:int(np.sum(pred==k)) for k in LABELS}},
      "improvements_over_v1_design":[
        "Black-border-aware fundus crop before resizing",
        "128x128 multi-channel HOG rather than 64x64-only descriptors",
        "Green-channel contrast enhancement and LBP texture features",
        "HSV color histograms and illumination quantiles",
        "Expanded class-balanced model and hyperparameter search"],
      "limitations":[
        "Research use only; no clinical validation or clinical deployment.",
        "Official test split was previously exposed; diagnostic only.",
        "No patient/site identifiers for grouped validation.",
        "Small and imbalanced cohort; external cohort and prospective validation required.",
        "Ordinal MAE/RMSE assume equally spaced grades and are secondary metrics."]}
    out=ROOT/"artifacts/idrid"; out.mkdir(parents=True,exist_ok=True)
    import joblib
    joblib.dump(selected,out/"idrid_v2_selected_model.joblib")
    (out/"idrid_v2_metrics.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps(report,indent=2,ensure_ascii=False))

if __name__=="__main__": main()
