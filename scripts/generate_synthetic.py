from pathlib import Path
import numpy as np,pandas as pd
rng=np.random.default_rng(42);n=1200;out=Path(__file__).resolve().parents[1]/"data"/"processed";out.mkdir(parents=True,exist_ok=True)
df=pd.DataFrame({"record_id":[f"SYN-{i:05d}" for i in range(n)],"site_id":rng.choice(["SITE-A","SITE-B","SITE-C"],n),"age_band":rng.choice(["18-39","40-59","60-79","80+"],n,p=[.08,.32,.48,.12]),"sex":rng.choice(["F","M","U"],n,p=[.51,.47,.02]),"diagnosis_code":rng.choice(["DME","DR","NO_DR","OTHER"],n,p=[.25,.3,.3,.15]),"modality":rng.choice(["OCT","FUNDUS","CLINICAL"],n,p=[.45,.4,.15]),"laterality":rng.choice(["L","R","BILATERAL"],n),"visual_acuity":np.clip(rng.normal(.65,.2,n),.05,1),"central_subfield_thickness":np.where(rng.random(n)<.45,rng.normal(315,65,n),np.nan),"followup_days":rng.choice([30,60,90,180,365,np.nan],n,p=[.1,.1,.25,.2,.2,.15]),"is_synthetic":True})
df.loc[rng.choice(n,70,replace=False),"visual_acuity"]=np.nan
df.to_csv(out/"synthetic_cohort.csv",index=False);print(f"Wrote {len(df)} synthetic records")
