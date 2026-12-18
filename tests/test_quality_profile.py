import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.quality import profile_dataframe


def test_profile_reports_aggregate_completeness_duplicates_and_ranges():
    frame = pd.DataFrame({
        "record_id": ["r1", "r1", "r3"],
        "visual_acuity": [0.8, 1.4, None],
        "central_subfield_thickness": [300, 40, 500],
        "followup_days": [30, -1, None],
        "is_synthetic": [True, True, True],
    })
    result = profile_dataframe(frame)
    assert result["records"] == 3
    assert result["missing_cells"] == 2
    assert result["duplicate_identifier_rows"] == 2
    assert result["identifier_field"] == "record_id"
    assert result["synthetic_status"] is True
    assert result["range_violations"] == {
        "visual_acuity": 1,
        "central_subfield_thickness": 1,
        "followup_days": 1,
    }
    assert result["policy"].startswith("Aggregate profiling only")


def test_profile_marks_mixed_synthetic_provenance():
    frame = pd.DataFrame({"is_synthetic": [True, False]})
    assert profile_dataframe(frame)["synthetic_status"] == "mixed_or_unknown"


def test_empty_dataset_is_safe():
    result = profile_dataframe(pd.DataFrame(columns=["record_id", "visual_acuity"]))
    assert result["records"] == 0
    assert result["missing_cells"] == 0
    assert result["fields"][0]["completeness"] == 0.0
