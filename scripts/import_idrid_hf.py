"""Download IDRiD Parquet shards using Hugging Face's live Parquet API.

Only derived tabular metadata is exported; image payloads stay outside Git.
"""
from pathlib import Path
import datetime
import hashlib
import json
import re

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw" / "idrid"
OUT.mkdir(parents=True, exist_ok=True)
RAW.mkdir(parents=True, exist_ok=True)

DATASET = "amin-nejad/idrid-disease-grading"
API_URL = f"https://huggingface.co/api/datasets/{DATASET}/parquet"
EXPECTED_ROWS = {"train": 413, "test": 103}


def get_split_urls(payload):
    """Normalize the Hub API response across its config/split response shape."""
    if not isinstance(payload, dict):
        raise ValueError("Unexpected Hugging Face Parquet API response")
    config = payload.get("default", payload)
    if not isinstance(config, dict):
        raise ValueError("No default dataset config in Parquet API response")
    result = {}
    for split in EXPECTED_ROWS:
        urls = config.get(split)
        if isinstance(urls, str):
            urls = [urls]
        if not isinstance(urls, list) or not urls:
            raise ValueError(f"No Parquet URL returned for split: {split}")
        if not all(isinstance(url, str) and url.startswith("https://") for url in urls):
            raise ValueError(f"Invalid Parquet URL in split: {split}")
        result[split] = urls
    return result


session = requests.Session()
session.headers.update({"User-Agent": "PetroPalaToos-Roche-RFP-data-import/1.0"})
api_response = session.get(API_URL, timeout=(20, 60))
api_response.raise_for_status()
split_urls = get_split_urls(api_response.json())

frames = []
downloads = {}
image_root = RAW / "images"
image_root.mkdir(parents=True, exist_ok=True)
images_extracted = 0
for split, urls in split_urls.items():
    split_frames = []
    downloads[split] = []
    for shard_index, url in enumerate(urls):
        filename = f"{split}-{shard_index:05d}-of-{len(urls):05d}.parquet"
        path = RAW / filename
        if not path.exists() or path.stat().st_size == 0:
            with session.get(url, stream=True, timeout=(30, 240)) as response:
                response.raise_for_status()
                temp_path = path.with_suffix(".parquet.part")
                with temp_path.open("wb") as target:
                    for chunk in response.iter_content(8 * 1024 * 1024):
                        if chunk:
                            target.write(chunk)
                temp_path.replace(path)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        downloads[split].append({
            "filename": filename, "sha256": digest,
            "bytes": path.stat().st_size, "url": url,
        })
        frame = pd.read_parquet(path, engine="pyarrow")
        if "image" in frame.columns:
            def extract_image(item, row_index):
                global images_extracted
                if not isinstance(item, dict):
                    return None
                image_name = Path(str(item.get("path") or "")).name
                image_bytes = item.get("bytes")
                if image_name and isinstance(image_bytes, (bytes, bytearray)):
                    suffix = Path(image_name).suffix.lower() or ".jpg"
                    # Preserve split/shard identity: some Parquet splits reuse basenames.
                    # A basename-only target can silently map test rows to train bytes.
                    safe_name = f"{split}-{shard_index:05d}-{row_index:06d}-{Path(image_name).stem}{suffix}"
                    target = image_root / safe_name
                    if not target.exists():
                        target.write_bytes(image_bytes)
                    images_extracted += 1
                    return safe_name
                return image_name or None

            frame["image_path"] = [
                extract_image(item, row_index)
                for row_index, item in enumerate(frame["image"].tolist())
            ]
            frame = frame.drop(columns=["image"])
        frame["split"] = split
        frame["dataset"] = "IDRiD"
        frame["patient_id"] = None
        frame["site_id"] = None
        frame["is_synthetic"] = False
        split_frames.append(frame)
    split_frame = pd.concat(split_frames, ignore_index=True, sort=False)
    if len(split_frame) != EXPECTED_ROWS[split]:
        raise ValueError(
            f"{split} row count mismatch: expected {EXPECTED_ROWS[split]}, "
            f"got {len(split_frame)}"
        )
    frames.append(split_frame)

meta = pd.concat(frames, ignore_index=True, sort=False)
meta["source_record_id"] = meta["split"].astype(str) + ":" + meta.groupby("split").cumcount().astype(str)
metadata_path = OUT / "idrid_metadata.csv"
meta.to_csv(metadata_path, index=False)

label_cols = [col for col in meta.columns if col.lower() in {"label", "class_label", "dr_grade", "dme_grade"}]
distribution = {col: meta[col].value_counts(dropna=False).to_dict() for col in label_cols}
manifest = {
    "dataset": DATASET,
    "original_source": "https://ieee-dataport.org/open-access/indian-diabetic-retinopathy-image-dataset-idrid",
    "retrieval_mirror": f"https://huggingface.co/datasets/{DATASET}",
    "parquet_api": API_URL,
    "license": "CC-BY-4.0 as declared by mirror; verify original terms before redistribution",
    "rows": len(meta),
    "expected_split_rows": EXPECTED_ROWS,
    "columns": list(meta.columns),
    "label_distributions": distribution,
    "shards": downloads,
    "patient_id_available": False,
    "site_id_available": False,
    "images_extracted_to_runner_workspace": images_extracted,
    "image_directory": "data/raw/idrid/images",
    "image_bytes_committed_to_git": False,
    "retrieved_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "metadata_sha256": hashlib.sha256(metadata_path.read_bytes()).hexdigest(),
}
(OUT / "idrid_manifest.json").write_text(
    json.dumps(manifest, indent=2, ensure_ascii=False, default=str), encoding="utf-8"
)
print(json.dumps(manifest, indent=2, ensure_ascii=False, default=str))
