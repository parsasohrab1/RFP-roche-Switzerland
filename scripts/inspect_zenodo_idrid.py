"""Verify the official IDRiD grading archive and inspect the disputed source records."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import requests

RECORD_ID = "17219542"
ARCHIVE_NAME = "B. Disease Grading.zip"
MIRROR_DUPLICATE_SHA256 = "505330878f4d4186a71b8001570100b82b6b05cb431e81e2c259d8c584314708"
DISPUTED = {
    "train": {"image": "IDRiD_118.jpg", "mirror_label": 0},
    "test": {"image": "IDRiD_064.jpg", "mirror_label": 3},
}
HEADERS = {"User-Agent": "IDRiD-research-data-validation/1.1"}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def find_csv_rows(archive: ZipFile, image_name: str) -> list[dict]:
    stem = Path(image_name).stem.casefold()
    matches = []
    for info in archive.infolist():
        if not info.filename.lower().endswith(".csv"):
            continue
        with archive.open(info) as handle:
            text = handle.read().decode("utf-8-sig", errors="replace").splitlines()
        if not text:
            continue
        rows = csv.DictReader(text)
        for row in rows:
            values = [str(value or "").strip() for value in row.values()]
            if any(stem == Path(value).stem.casefold() or stem in value.casefold() for value in values):
                matches.append({"csv": info.filename, "row": row})
    return matches


def main():
    response = requests.get(
        f"https://zenodo.org/api/records/{RECORD_ID}", headers=HEADERS, timeout=(20, 60)
    )
    response.raise_for_status()
    record = response.json()
    target = next((item for item in record.get("files", []) if item.get("key") == ARCHIVE_NAME), None)
    if target is None:
        raise RuntimeError(f"Zenodo record does not contain {ARCHIVE_NAME}")

    archive_path = Path("/tmp/idrid-disease-grading.zip")
    with requests.get(target["links"]["self"], headers=HEADERS, stream=True, timeout=(30, 300)) as stream:
        stream.raise_for_status()
        with archive_path.open("wb") as output:
            for chunk in stream.iter_content(8 * 1024 * 1024):
                if chunk:
                    output.write(chunk)

    checksum_type, expected_checksum = target["checksum"].split(":", 1)
    digest = hashlib.new(checksum_type)
    with archive_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    checksum_valid = digest.hexdigest().lower() == expected_checksum.lower()
    if not checksum_valid:
        raise RuntimeError(
            f"Original archive checksum mismatch: expected {target['checksum']}, "
            f"got {checksum_type}:{digest.hexdigest()}"
        )
    if archive_path.stat().st_size != target["size"]:
        raise RuntimeError("Original archive byte size does not match Zenodo metadata")

    report = {
        "record_id": RECORD_ID,
        "record_title": record.get("metadata", {}).get("title"),
        "license": record.get("metadata", {}).get("license", {}).get("id"),
        "archive": ARCHIVE_NAME,
        "archive_bytes": archive_path.stat().st_size,
        "zenodo_checksum": target["checksum"],
        "archive_checksum_verified": checksum_valid,
        "disputed_records": {},
    }

    with ZipFile(archive_path) as archive:
        bad_member = archive.testzip()
        if bad_member:
            raise RuntimeError(f"Corrupt ZIP member: {bad_member}")
        for split, expected in DISPUTED.items():
            suffix = f"/{ 'a. Training Set' if split == 'train' else 'b. Testing Set'}/{expected['image']}"
            matches = [item for item in archive.infolist() if item.filename.endswith(suffix)]
            if len(matches) != 1:
                raise RuntimeError(f"Expected one official {split} image for {expected['image']}; found {len(matches)}")
            payload = archive.read(matches[0])
            rows = find_csv_rows(archive, expected["image"])
            report["disputed_records"][split] = {
                "archive_path": matches[0].filename,
                "archive_image_sha256": sha256(payload),
                "matches_mirror_duplicate_sha256": sha256(payload) == MIRROR_DUPLICATE_SHA256,
                "mirror_label": expected["mirror_label"],
                "official_annotation_rows": rows,
            }

    train_hash = report["disputed_records"]["train"]["archive_image_sha256"]
    test_hash = report["disputed_records"]["test"]["archive_image_sha256"]
    report["official_archive_disputed_images_identical"] = train_hash == test_hash
    report["source_vs_mirror_duplicate_resolution"] = (
        "official archive has distinct image bytes; mirror payload collision confirmed"
        if train_hash != test_hash and not any(
            row["matches_mirror_duplicate_sha256"] for row in report["disputed_records"].values()
        )
        else "requires manual review; inspect hashes and original annotation rows"
    )

    output = Path("artifacts/idrid/original_source_integrity.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if report["official_archive_disputed_images_identical"]:
        raise RuntimeError("Official source archive also contains identical disputed image bytes; manual review required")


if __name__ == "__main__":
    main()
