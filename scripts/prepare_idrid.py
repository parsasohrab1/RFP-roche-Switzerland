from pathlib import Path
import zipfile,pandas as pd,json,hashlib,argparse
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--archive',required=True);a=p.parse_args()
zpath=Path(a.archive); out=ROOT/'data/raw/idrid';out.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(zpath) as z:z.extractall(out)
csvs=list(out.rglob('*.csv'))
if not csvs: raise SystemExit('No CSV found. Download the official IDRiD Disease Grading ZIP first.')
frames=[]
for f in csvs:
 try:
  d=pd.read_csv(f);d['source_file']=str(f.relative_to(ROOT));frames.append(d)
 except Exception as e: print('Skip',f,e)
if not frames: raise SystemExit('No readable metadata CSV')
df=pd.concat(frames,ignore_index=True,sort=False);df['dataset']='IDRiD';df['patient_id']=pd.NA;df['site_id']=pd.NA
outp=ROOT/'data/processed';outp.mkdir(parents=True,exist_ok=True);df.to_csv(outp/'idrid_metadata.csv',index=False)
manifest={'archive':zpath.name,'sha256':hashlib.sha256(zpath.read_bytes()).hexdigest(),'csv_files':[str(x.relative_to(ROOT)) for x in csvs],'rows':len(df),'patient_id_available':False,'site_id_available':False,'validation_claim':False}
(outp/'idrid_manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest,indent=2))