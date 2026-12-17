from pathlib import Path
import subprocess,sys,pandas as pd
def test_synthetic_generation():
 root=Path(__file__).resolve().parents[1]
 subprocess.run([sys.executable,str(root/"scripts"/"generate_synthetic.py")],check=True)
 df=pd.read_csv(root/"data"/"processed"/"synthetic_cohort.csv")
 assert len(df)==1200
 assert df["is_synthetic"].all()
 assert df["record_id"].str.startswith("SYN-").all()
