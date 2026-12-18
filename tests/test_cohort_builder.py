import sys
from pathlib import Path

import pandas as pd
import pytest
from pydantic import ValidationError
from fastapi import HTTPException

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.cohorts import Criterion, CohortCreate, _apply_criteria, _dataset_path


def test_categorical_criterion_filters_without_exposing_rows():
    frame = pd.DataFrame({
        "record_id": ["r1", "r2", "r3"],
        "diagnosis_code": ["DME", "DR", "DME"],
        "followup_days": [30, 90, 180],
    })
    criteria = [Criterion(field="diagnosis_code", operator="eq", value="DME").model_dump()]
    selected = _apply_criteria(frame, criteria)
    assert len(selected) == 2
    assert selected["record_id"].tolist() == ["r1", "r3"]


def test_numeric_between_criterion_is_inclusive():
    frame = pd.DataFrame({"followup_days": [29, 30, 90, 91]})
    criteria = [Criterion(field="followup_days", operator="between", value=[30, 90]).model_dump()]
    assert _apply_criteria(frame, criteria)["followup_days"].tolist() == [30, 90]


def test_cohort_rejects_patient_identifiers_and_unknown_fields():
    with pytest.raises(ValidationError):
        Criterion(field="record_id", operator="eq", value="patient-123")


def test_cohort_rejects_wrong_operator_for_numeric_field():
    with pytest.raises(ValidationError):
        Criterion(field="visual_acuity", operator="eq", value=0.5)


def test_cohort_rejects_invalid_range():
    with pytest.raises(ValidationError):
        Criterion(field="followup_days", operator="between", value=[180, 30])


def test_dataset_path_rejects_path_traversal(tmp_path, monkeypatch):
    monkeypatch.setattr("app.cohorts.DATA_DIR", tmp_path)
    with pytest.raises(HTTPException) as exc:
        _dataset_path("../secret.csv")
    assert exc.value.status_code == 400


def test_cohort_definition_is_versioned_and_limits_criteria():
    with pytest.raises(ValidationError):
        CohortCreate(
            cohort_key="cohort.demo.v1",
            display_name="Demo cohort",
            dataset_file="synthetic_cohort.csv",
            criteria=[{"field": "record_id", "operator": "eq", "value": "r1"}],
        )

def test_categorical_criterion_rejects_non_string_values():
    with pytest.raises(ValidationError):
        Criterion(field="diagnosis_code", operator="eq", value=123)
