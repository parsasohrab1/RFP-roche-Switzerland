import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.model_registry import ModelCardInput

HASH = "a" * 64
BASE = {
    "model_key": "retina.dme.baseline",
    "version": "0.1.0",
    "task": "research classification",
    "algorithm": "logistic regression",
    "dataset_key": "synthetic_retina_v1",
    "dataset_sha256": HASH,
    "code_commit": "abcdef1234567",
    "evaluation_protocol": "synthetic development benchmark",
    "split_strategy": "patient-level fixed seed split",
    "metrics": {"auroc": 0.71},
    "validation_status": "synthetic_only",
    "limitations": "Synthetic-only results; no clinical interpretation.",
}


def test_synthetic_model_card_is_explicitly_labelled():
    card = ModelCardInput(**BASE)
    assert card.validation_status.value == "synthetic_only"
    assert card.metrics["auroc"] == 0.71


def test_synthetic_status_requires_synthetic_dataset_key():
    with pytest.raises(ValidationError):
        ModelCardInput(**{**BASE, "dataset_key": "idrid_official"})


def test_verified_holdout_requires_metrics_and_evidence_uri():
    payload = {
        **BASE,
        "dataset_key": "idrid_official",
        "validation_status": "held_out_evidence_recorded",
        "evidence_uri": "https://example.org/evaluation-report",
    }
    with pytest.raises(ValidationError):
        ModelCardInput(**{**payload, "metrics": {}})


def test_verified_external_status_requires_evidence_uri():
    with pytest.raises(ValidationError):
        ModelCardInput(**{
            **BASE,
            "dataset_key": "external_cohort_01",
            "validation_status": "external_validation_evidence_recorded",
            "evidence_uri": None,
        })


def test_blocked_model_cannot_publish_metrics():
    with pytest.raises(ValidationError):
        ModelCardInput(**{**BASE, "validation_status": "blocked"})


def test_metrics_reject_nan_and_infinity():
    with pytest.raises(ValidationError):
        ModelCardInput(**{**BASE, "metrics": {"auroc": float("nan")}})
    with pytest.raises(ValidationError):
        ModelCardInput(**{**BASE, "metrics": {"auroc": float("inf")}})


def test_hashes_must_be_sha256():
    with pytest.raises(ValidationError):
        ModelCardInput(**{**BASE, "dataset_sha256": "bad"})


def test_model_card_rejects_unexpected_fields():
    with pytest.raises(ValidationError):
        ModelCardInput(**{**BASE, "patient_id": "P-001"})
