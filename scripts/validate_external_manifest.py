#!/usr/bin/env python3
"""Validate a normalized, metadata-only external retinal cohort manifest.

Expected columns: image_id, patient_id, camera, icdr_grade, split.
The script deliberately reads metadata only; it does not open or copy image files.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

REQUIRED = {"image_id", "patient_id", "camera", "icdr_grade", "split"}
ALLOWED_GRADES = {str(i) for i in range(5)}
ALLOWED_SPLITS = {"train", "validation", "test", "external_test"}


def validate_manifest(path: Path) -> dict:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        columns = set(reader.fieldnames or [])
        missing = sorted(REQUIRED - columns)
        if missing:
            raise ValueError("Missing required columns: " + ", ".join(missing))

        seen_images: set[str] = set()
        patient_splits: dict[str, set[str]] = defaultdict(set)
        split_counts: Counter[str] = Counter()
        grade_counts: Counter[str] = Counter()
        camera_counts: Counter[str] = Counter()
        rows = 0

        for line_number, row in enumerate(reader, start=2):
            rows += 1
            image_id = (row.get("image_id") or "").strip()
            patient_id = (row.get("patient_id") or "").strip()
            camera = (row.get("camera") or "").strip()
            grade = (row.get("icdr_grade") or "").strip()
            split = (row.get("split") or "").strip().lower()

            if not image_id:
                raise ValueError(f"Empty image_id at CSV line {line_number}")
            if image_id in seen_images:
                raise ValueError(f"Duplicate image_id at CSV line {line_number}")
            seen_images.add(image_id)

            if not patient_id:
                raise ValueError(f"Empty patient_id at CSV line {line_number}")
            if not camera:
                raise ValueError(f"Empty camera at CSV line {line_number}")
            if grade not in ALLOWED_GRADES:
                raise ValueError(f"Invalid icdr_grade at CSV line {line_number}; expected 0-4")
            if split not in ALLOWED_SPLITS:
                raise ValueError(
                    f"Invalid split at CSV line {line_number}; "
                    f"expected one of {', '.join(sorted(ALLOWED_SPLITS))}"
                )

            patient_splits[patient_id].add(split)
            split_counts[split] += 1
            grade_counts[grade] += 1
            camera_counts[camera] += 1

    if rows == 0:
        raise ValueError("Manifest contains no data rows")

    leakage = sum(1 for splits in patient_splits.values() if len(splits) > 1)
    if leakage:
        raise ValueError(
            f"Patient leakage detected: {leakage} patient(s) occur in multiple splits"
        )

    return {
        "status": "valid",
        "rows": rows,
        "unique_patients": len(patient_splits),
        "patient_split_leakage": 0,
        "split_image_counts": dict(sorted(split_counts.items())),
        "icdr_grade_image_counts": dict(sorted(grade_counts.items())),
        "camera_image_counts": dict(sorted(camera_counts.items())),
        "metadata_only": True,
        "clinical_validation_claim": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--output", type=Path, help="Optional JSON summary path")
    args = parser.parse_args()

    try:
        result = validate_manifest(args.manifest)
    except (OSError, UnicodeError, csv.Error, ValueError) as exc:
        print(json.dumps({"status": "invalid", "error": str(exc)}, indent=2), file=sys.stderr)
        return 2

    rendered = json.dumps(result, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
