"""Compatibility entry point; all benchmark logic lives in benchmark_models.py."""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description="Run the unified research-only multi-model benchmark.")
parser.add_argument("--input", default="data/processed/synthetic_cohort.csv")
parser.add_argument("--target", default="diagnosis_code")
parser.add_argument("--patient-col", default="patient_id")
parser.add_argument("--site-col", default="site_id")
args = parser.parse_args()

command = [
    sys.executable,
    str(ROOT / "scripts" / "benchmark_models.py"),
    "--input", args.input,
    "--target", args.target,
    "--patient-col", args.patient_col,
    "--site-col", args.site_col,
]
raise SystemExit(subprocess.call(command, cwd=ROOT))
