"""Fetch the CC-BY-4.0 IDRiD disease-grading mirror and export labels/metadata."""
from pathlib import Path
import json, hashlib, datetime
import pandas as pd
from datasets import load_dataset
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"data"/"processed"; OUT.mkdir(parents=True,exist_ok=True)
REPO="amin-nejad/idrid-disease-grading"
ds=load_dataset(REPO)
frames=[]
for split in ds:
    part=ds[split]; rows=[]
    for i,rec in enumerate(part):
        image=rec.get("image"); image_path=image.get("path") if isinstance(image,dict) else None
        label=rec.get("label"); label_text=None
        try: label_text=part.features["label"].int2str(label)
        except Exception: pass
        rows.append({"record_index":i,"split":split,"image_path":image_path,"label":label,"label_text":label_text,"dataset":"IDRiD","patient_id":None,"site_id":None,"is_synthetic":False})
    frames.append(pd.DataFrame(rows))
meta=pd.concat(frames,ignore_index=True)
meta.to_csv(OUT/"idrid_metadata.csv",index=False)
manifest={"dataset":REPO,"upstream_original":"https://ieee-dataport.org/open-access/indian-diabetic-retinopathy-image-dataset-idrid","mirror":"https://huggingface.co/datasets/amin-nejad/idrid-disease-grading","license":"CC-BY-4.0 (verify upstream terms before redistribution)","rows":len(meta),"splits":meta.groupby("split").size().to_dict(),"label_distribution":meta.groupby(["split","label","label_text"],dropna=False).size().reset_index(name="n").to_dict(orient="records"),"patient_id_available":False,"site_id_available":False,"images_committed_to_github":False,"retrieved_at_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"metadata_sha256":hashlib.sha256((OUT/"idrid_metadata.csv").read_bytes()).hexdigest()}
(OUT/"idrid_manifest.json").write_text(json.dumps(manifest,indent=2,ensure_ascii=False))
print(json.dumps(manifest,indent=2,ensure_ascii=False))
