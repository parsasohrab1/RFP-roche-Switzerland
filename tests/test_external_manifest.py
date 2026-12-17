import csv
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate_external_manifest.py"


def write_manifest(path, rows):
    fields = ["image_id", "patient_id", "camera", "icdr_grade", "split"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def run_validator(path):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--manifest", str(path)],
        capture_output=True,
        text=True,
    )


def test_valid_manifest_reports_zero_patient_leakage(tmp_path):
    manifest = tmp_path / "manifest.csv"
    write_manifest(manifest, [
        {"image_id": "img-1", "patient_id": "p-1", "camera": "Canon", "icdr_grade": "0", "split": "external_test"},
        {"image_id": "img-2", "patient_id": "p-2", "camera": "Nikon", "icdr_grade": "2", "split": "external_test"},
    ])
    result = run_validator(manifest)
    assert result.returncode == 0, result.stderr
    assert '"patient_split_leakage": 0' in result.stdout
    assert '"clinical_validation_claim": false' in result.stdout


def test_rejects_patient_leakage_across_splits(tmp_path):
    manifest = tmp_path / "manifest.csv"
    write_manifest(manifest, [
        {"image_id": "img-1", "patient_id": "p-1", "camera": "Canon", "icdr_grade": "0", "split": "train"},
        {"image_id": "img-2", "patient_id": "p-1", "camera": "Canon", "icdr_grade": "1", "split": "test"},
    ])
    result = run_validator(manifest)
    assert result.returncode == 2
    assert "Patient leakage detected" in result.stderr


def test_rejects_invalid_grade_and_duplicate_image(tmp_path):
    manifest = tmp_path / "manifest.csv"
    write_manifest(manifest, [
        {"image_id": "img-1", "patient_id": "p-1", "camera": "Canon", "icdr_grade": "5", "split": "test"},
    ])
    result = run_validator(manifest)
    assert result.returncode == 2
    assert "Invalid icdr_grade" in result.stderr

    write_manifest(manifest, [
        {"image_id": "img-1", "patient_id": "p-1", "camera": "Canon", "icdr_grade": "0", "split": "test"},
        {"image_id": "img-1", "patient_id": "p-2", "camera": "Nikon", "icdr_grade": "1", "split": "test"},
    ])
    result = run_validator(manifest)
    assert result.returncode == 2
    assert "Duplicate image_id" in result.stderr
