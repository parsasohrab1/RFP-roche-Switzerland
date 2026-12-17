"""Download public IDRiD disease-grading Parquet shards and export non-image metadata."""
from pathlib import Path
import datetime
import hashlib
import json

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)
BASE = "https://huggingface.co/datasets/amin-nejad/idrid-disease-grading/resolve/47f8027a2cbfae3253de4574b3f54b4c56f3bedc/data/"
SHARDS = {
    "train": "train-00000-of-00001-d81b05cdbfbe95cd.parquet",
    "test": "test-00000-of-00001-3eaaa0286c6f240e.parquet",
}

frames = []
downloads = {}
for split, filename in SHARDS.items():
    path = ROOT / "data" / "raw" / "idrid" / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    url = BASE + filename
    if not path.exists():
        with requests.get(url, stream=True, timeout=(30, 180)) as response:
            response.raise_for_status()
            with path.open("wb") as target:
                for chunk in response.iter_content(8 * 1024 * 1024):
                    if chunk:
                        target.write(chunk)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    downloads[split] = {
        "filename": filename, "sha256": digest,
        "bytes": path.stat().st_size, "url": url,
    }
    df = pd.read_parquet(path, engine="pyarrow")
    if "image" in df.columns:
        df["image_path"] = df["image"].map(
            lambda item: item.get("path") if isinstance(item, dict) else None
        )
        df = df.drop(columns=["image"])
    df["split"] = split
    df["dataset"] = "IDRiD"
    df["patient_id"] = None
    df["site_id"] = None
    df["is_synthetic"] = False
    frames.append(df)

meta = pd.concat(frames, ignore_index=True, sort=False)
meta["source_record_id"] = meta["split"].astype(str) + ":" + meta.index.astype(str)
metadata_path = OUT / "idrid_metadata.csv"
meta.to_csv(metadata_path, index=False)

label_cols = [
    col for col in meta.columns
    if col.lower() in {"label", "class_label", "dr_grade", "dme_grade"}
]
distribution = {
    col: meta[col].value_counts(dropna=False).to_dict()
    for col in label_cols
}
manifest = {
    "dataset": "IDRiD disease-grading",
    "original_source": "https://ieee-dataport.org/open-access/indian-diabetic-retinopathy-image-dataset-idrid",
    "retrieval_mirror": "https://huggingface.co/datasets/amin-nejad/idrid-disease-grading",
    "mirror_revision": "47f8027a2cbfae3253de4574b3f54b4c56f3bedc",
    "license": "CC-BY-4.0 as declared by mirror; verify original terms before redistribution",
    "rows": len(meta),
    "columns": list(meta.columns),
    "label_distributions": distribution,
    "shards": downloads,
    "patient_id_available": False,
    "site_id_available": False,
    "image_bytes_committed_to_git": False,
    "retrieved_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "metadata_sha256": hashlib.sha256(metadata_path.read_bytes()).hexdigest(),
}
(OUT / "idrid_manifest.json").write_text(
    json.dumps(manifest, indent=2, ensure_ascii=False, default=str),
    encoding="utf-8",
)
print(json.dumps(manifest, indent=2, ensure_ascii=False, default=str))
