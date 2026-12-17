from pathlib import Path
import pandas as pd,json,argparse
p=argparse.ArgumentParser();p.add_argument('--input',default='data/processed/idrid_metadata.csv');a=p.parse_args();df=pd.read_csv(a.input)
fields=[]
for c in df.columns:
 n=int(df[c].notna().sum());m=int(df[c].isna().sum());fields.append({'field':c,'observed':n,'missing':m,'coverage':round(n/len(df),4) if len(df) else 0,'action':'retain missingness; investigate source' if m else 'complete'})
out=Path('artifacts');out.mkdir(exist_ok=True);(out/'coverage_report.json').write_text(json.dumps({'rows':len(df),'policy':'No imputation, deletion, synthetic fill, or source mutation.','fields':fields},indent=2));print(pd.DataFrame(fields).to_string(index=False))