import argparse,json,hashlib,platform,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
import pandas as pd,numpy as np
from sklearn.model_selection import train_test_split,GroupKFold,cross_validate
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder,StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score,average_precision_score,accuracy_score
from sklearn.base import clone
p=argparse.ArgumentParser();p.add_argument('--input',default='data/processed/synthetic_cohort.csv');p.add_argument('--target',default='diagnosis_code');p.add_argument('--patient-col',default='patient_id');p.add_argument('--site-col',default='site_id');a=p.parse_args();df=pd.read_csv(a.input)
if a.target not in df:raise SystemExit('Target missing')
y=(df[a.target].astype(str)=='DME').astype(int);X=df.drop(columns=[a.target,'record_id','is_synthetic',a.patient_col,a.site_col],errors='ignore')
if y.nunique()!=2 or y.value_counts().min()<5:raise SystemExit('Insufficient binary class support')
cat=X.select_dtypes(include=['object','bool']).columns.tolist();num=X.select_dtypes(exclude=['object','bool']).columns.tolist();prep=ColumnTransformer([('num',Pipeline([('imp',SimpleImputer(strategy='median',add_indicator=True)),('scale',StandardScaler())]),num),('cat',Pipeline([('imp',SimpleImputer(strategy='most_frequent')),('oh',OneHotEncoder(handle_unknown='ignore'))]),cat)])
models={'LogisticRegression':LogisticRegression(max_iter=1500,class_weight='balanced',random_state=42),'RandomForest':RandomForestClassifier(n_estimators=300,min_samples_leaf=2,class_weight='balanced_subsample',random_state=42,n_jobs=-1)}
try:
 from xgboost import XGBClassifier
 models['XGBoost']=XGBClassifier(n_estimators=300,max_depth=4,learning_rate=.04,subsample=.85,colsample_bytree=.85,eval_metric='logloss',random_state=42,n_jobs=4)
except ImportError:print('XGBoost not installed; install optional dependency to benchmark it')
dataset_path=Path(a.input)
dataset_hash=hashlib.sha256(dataset_path.read_bytes()).hexdigest()
try: code_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True,stderr=subprocess.DEVNULL).strip()
except Exception: code_commit='unavailable'
synthetic_flag=bool('is_synthetic' in df.columns and df['is_synthetic'].fillna(False).astype(str).str.lower().isin(['true','1']).all())
evidence_tier='synthetic_only' if synthetic_flag else 'unverified_dataset'
res={'input':a.input,'rows':len(df),'models':{},'validation':{},'provenance':{'dataset_sha256':dataset_hash,'code_commit':code_commit,'executed_at_utc':datetime.now(timezone.utc).isoformat(),'python_version':platform.python_version(),'platform':platform.platform(),'synthetic_dataset_confirmed':synthetic_flag,'evidence_tier':evidence_tier,'metric_interpretation':'Development diagnostics only; random holdout and internal CV are not independent clinical or external validation.'}}
for mode,col in [('patient_level',a.patient_col),('site_level',a.site_col)]:
 if col not in df or df[col].isna().any() or df[col].nunique()<2:res['validation'][mode]={'status':'NOT_AVAILABLE','reason':'Reliable complete grouping IDs absent; random split is not a substitute.'};continue
 groups=df[col];cv=GroupKFold(n_splits=min(5,groups.nunique()));res['validation'][mode]={'status':'AVAILABLE','groups':int(groups.nunique()),'scores':{}}
 for name,est in models.items():
  try:
   s=cross_validate(Pipeline([('prep',clone(prep)),('model',clone(est))]),X,y,cv=cv,groups=groups,scoring=['roc_auc','average_precision'],error_score='raise');res['validation'][mode]['scores'][name]={'AUROC':float(np.mean(s['test_roc_auc'])),'AUPRC':float(np.mean(s['test_average_precision']))}
  except Exception as e:res['validation'][mode]['scores'][name]={'error':str(e)}
Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.25,random_state=42,stratify=y)
for name,est in models.items():
 m=Pipeline([('prep',clone(prep)),('model',clone(est))]);m.fit(Xtr,ytr);q=m.predict_proba(Xte)[:,1];res['models'][name]={'diagnostic_random_split_AUROC':float(roc_auc_score(yte,q)),'diagnostic_random_split_AUPRC':float(average_precision_score(yte,q)),'diagnostic_random_split_accuracy':float(accuracy_score(yte,q>=.5)),'evidence_tier':evidence_tier,'not_clinical_validation':True}
Path('artifacts').mkdir(exist_ok=True);Path('artifacts/model_comparison.json').write_text(json.dumps(res,indent=2))
manifest={'run_type':'model_benchmark','provenance':res['provenance'],'model_names':list(res['models']),'validation_modes':{k:v['status'] for k,v in res['validation'].items()},'report_file':'model_comparison.json','clinical_use':False}
Path('artifacts/model_run_manifest.json').write_text(json.dumps(manifest,indent=2))
print(json.dumps(res,indent=2))