"""Import IDRiD disease-grading data from the original Zenodo ZIP mirror.

The archive contains the original train/test directories and expert CSV labels.
The mirror's Parquet conversion is intentionally not used for image extraction.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import tempfile
import zipfile
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw" / "idrid"
IMAGE_OUT = RAW / "images"
OUT.mkdir(parents=True, exist_ok=True)
IMAGE_OUT.mkdir(parents=True, exist_ok=True)

RECORD_ID = "17219542"
EXPECTED_MD5 = "b9239a4b956021a1cf0225522f11f58f"
EXPECTED_ROWS = {"train": 413, "test": 103}
API = f"https://zenodo.org/api/records/{RECORD_ID}"
HEADERS = {"User-Agent": "IDRiD-research-data-validation/1.0"}


def normalize(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.lower())


def find_column(columns, candidates):
    normalized = {normalize(c): c for c in columns}
    for candidate in candidates:
        if candidate in normalized:
            return normalized[candidate]
    raise ValueError(f"Required CSV column not found; columns={list(columns)}")


def main():
    response = requests.get(API, headers=HEADERS, timeout=(20, 60))
    response.raise_for_status()
    record = response.json()
    if record.get("id") != int(RECORD_ID):
        raise ValueError("Unexpected Zenodo record ID")
    license_id = (record.get("metadata", {}).get("license") or {}).get("id")
    target = next((f for f in record.get("files", [])
                   if f.get("key") == "B. Disease Grading.zip"), None)
    if not target:
        raise ValueError("Original Disease Grading archive missing from Zenodo record")
    archive_bytes = bytearray()
    with requests.get(target["links"]["self"], headers=HEADERS, stream=True,
                      timeout=(30, 300)) as r:
        r.raise_for_status()
        for chunk in r.iter_content(8 * 1024 * 1024):
            if chunk:
                archive_bytes.extend(chunk)
    archive_md5 = hashlib.md5(archive_bytes).hexdigest()
    if archive_md5 != EXPECTED_MD5:
        raise ValueError(f"Zenodo archive MD5 mismatch: {archive_md5}")

    zf = zipfile.ZipFile(io.BytesIO(archive_bytes))
    members = zf.namelist()
    image_members = {"train": {}, "test": {}}
    label_members = {}
    for member in members:
        normalized = member.replace("\\", "/")
        if not normalized.lower().endswith(".jpg"):
            if normalized.lower().endswith(".csv"):
                label_members[Path(normalized).name.lower()] = member
            continue
        low = normalized.lower()
        split = "train" if "training set/" in low else ("test" if "testing set/" in low else None)
        if split:
            image_members[split][Path(normalized).name.lower()] = member

    if {k: len(v) for k, v in image_members.items()} != EXPECTED_ROWS:
        raise ValueError(f"Original archive image counts mismatch: { {k: len(v) for k,v in image_members.items()} }")

    label_paths = {}
    for split in ("train", "test"):
        token = "training" if split == "train" else "testing"
        matches = [v for k, v in label_members.items() if token in k and "label" in k]
        if len(matches) != 1:
            raise ValueError(f"Could not uniquely locate {split} expert label CSV: {matches}")
        label_paths[split] = matches[0]

    rows, hashes = [], {"train": {}, "test": {}}
    for split in ("train", "test"):
        raw_csv = zf.read(label_paths[split]).decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(raw_csv))
        image_col = find_column(reader.fieldnames, ["imagename", "imageno", "imagenumber", "image"])
        dr_col = find_column(reader.fieldnames, ["retinopathygrade", "drgrade", "diseaseseveritygrade"])
        dme_col = find_column(reader.fieldnames, ["riskofmacularedema", "riskofdme", "dmegrade", "dmerisk"])
        seen = set()
        for record_row in reader:
            image_id = str(record_row[image_col]).strip()
            image_name = Path(image_id).name.lower()
            if not image_name.endswith(".jpg"):
                image_name += ".jpg"
            if image_name in seen:
                raise ValueError(f"Duplicate image ID in {split} label CSV: {image_name}")
            seen.add(image_name)
            if image_name not in image_members[split]:
                raise ValueError(f"Label has no image in original {split} folder: {image_name}")
            member = image_members[split][image_name]
            payload = zf.read(member)
            digest = hashlib.sha256(payload).hexdigest()
            hashes[split][image_name] = digest
            safe_name = f"{split}-{image_name}"
            (IMAGE_OUT / safe_name).write_bytes(payload)
            rows.append({
                "image_path": safe_name,
                "label": int(record_row[dr_col]),
                "dme_grade": int(record_row[dme_col]),
                "split": split,
                "dataset": "IDRiD",
                "patient_id": None,
                "site_id": None,
                "is_synthetic": False,
                "source_record_id": f"{split}:{image_id}",
                "source_archive_member": member,
                "source_label_csv": label_paths[split],
                "image_sha256": digest,
            })
        if len(seen) != EXPECTED_ROWS[split]:
            raise ValueError(f"{split} labels mismatch: {len(seen)}")
        if seen != set(image_members[split]):
            missing = sorted(set(image_members[split]) - seen)
            raise ValueError(f"{split} archive images without labels: {missing[:10]}")

    overlap = set(hashes["train"].values()) & set(hashes["test"].values())
    frame = pd.DataFrame(rows)
    integrity = {
        "dataset": "IDRiD Disease Grading",
        "record_id": RECORD_ID,
        "archive_file": target["key"],
        "archive_md5_expected": EXPECTED_MD5,
        "archive_md5_verified": archive_md5,
        "archive_checksum_verified": True,
        "archive_image_counts": {k: len(v) for k, v in image_members.items()},
        "label_row_counts": {k: int((frame.split == k).sum()) for k in EXPECTED_ROWS},
        "cross_split_exact_duplicate_hashes": len(overlap),
        "policy": "STOP: preserve official partitions; no silent deduplication, relabelling, or split reassignment",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    if overlap:
        audit = frame.loc[frame.image_sha256.isin(overlap), [
            "source_record_id", "image_path", "label", "dme_grade", "split",
            "source_archive_member", "source_label_csv", "image_sha256"
        ]].sort_values(["image_sha256", "split"])
        conflicts = []
        for digest, group in audit.groupby("image_sha256"):
            conflicts.append({
                "sha256": digest,
                "records": group[["source_record_id", "split", "label", "dme_grade"]].to_dict("records"),
                "retinopathy_grade_conflict": bool(group.label.nunique() > 1),
                "dme_grade_conflict": bool(group.dme_grade.nunique() > 1),
            })
        integrity["duplicate_audit"] = conflicts
        integrity["affected_records"] = int(len(audit))
        (ROOT / "artifacts" / "idrid").mkdir(parents=True, exist_ok=True)
        audit.to_csv(ROOT / "artifacts" / "idrid" / "train_test_duplicate_image_audit.csv", index=False)
        (ROOT / "artifacts" / "idrid" / "train_test_duplicate_image_audit.json").write_text(
            json.dumps(integrity, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        (ROOT / "artifacts" / "idrid" / "original_source_integrity.json").write_text(
            json.dumps(integrity, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        raise ValueError(
            f"Original Zenodo archive contains {len(overlap)} exact cross-split duplicate image(s); "
            "audit artifacts written; model evaluation blocked"
        )

    output = OUT / "idrid_metadata.csv"
    frame.to_csv(output, index=False)
    manifest = {
        "dataset": "IDRiD Disease Grading",
        "original_source": "https://ieee-dataport.org/open-access/indian-diabetic-retinopathy-image-dataset-idrid",
        "archive_source": f"https://zenodo.org/records/{RECORD_ID}",
        "record_id": RECORD_ID,
        "license_declared_by_zenodo": license_id,
        "archive_file": target["key"],
        "archive_md5_expected": EXPECTED_MD5,
        "archive_md5_verified": archive_md5,
        "rows": len(frame),
        "split_rows": {k: int((frame.split == k).sum()) for k in EXPECTED_ROWS},
        "cross_split_exact_duplicate_hashes": len(overlap),
        "label_distributions": {k: {str(label): int(count) for label, count in frame.loc[frame.split == k, "label"].value_counts().sort_index().items()} for k in EXPECTED_ROWS},
        "dme_grade_distributions": {k: {str(label): int(count) for label, count in frame.loc[frame.split == k, "dme_grade"].value_counts().sort_index().items()} for k in EXPECTED_ROWS},
        "patient_id_available": False,
        "site_id_available": False,
        "metadata_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    (OUT / "idrid_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(manifest, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
