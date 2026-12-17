import argparse
from pathlib import Path
import pandas as pd,joblib
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder,StandardScaler
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score,average_precision_score,classification_report
from sklearn.model_selection import train_test_split
p=argparse.ArgumentParser();p.add_argument("--input",default="data/processed/synthetic_cohort.csv");p.add_argument("--target",default="diagnosis_code");a=p.parse_args()
df=pd.read_csv(a.input)
if a.target not in df:raise SystemExit(f"Missing target {a.target}")
y=(df[a.target]=="DME").astype(int);X=df.drop(columns=[a.target,"record_id","is_synthetic"],errors="ignore")
if y.nunique()!=2 or y.value_counts().min()<10:raise SystemExit("Insufficient class support")
cat=X.select_dtypes(include=["object","bool"]).columns.tolist();num=X.select_dtypes(exclude=["object","bool"]).columns.tolist()
prep=ColumnTransformer([("num",Pipeline([("imp",SimpleImputer(strategy="median")),("scale",StandardScaler())]),num),("cat",Pipeline([("imp",SimpleImputer(strategy="most_frequent")),("oh",OneHotEncoder(handle_unknown="ignore"))]),cat)])
model=Pipeline([("prep",prep),("clf",HistGradientBoostingClassifier(max_iter=100,learning_rate=.06,max_leaf_nodes=15,random_state=42))])
Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.25,random_state=42,stratify=y);model.fit(Xtr,ytr);prob=model.predict_proba(Xte)[:,1]
print({"AUROC":roc_auc_score(yte,prob),"AUPRC":average_precision_score(yte,prob)});print(classification_report(yte,(prob>=.5).astype(int)))
out=Path("artifacts");out.mkdir(exist_ok=True);joblib.dump(model,out/"research_baseline.joblib")
(out/"MODEL_CARD.txt").write_text("Research demonstration only. Synthetic scores are not clinical performance. External, patient-level and site-held-out validation is mandatory.")
