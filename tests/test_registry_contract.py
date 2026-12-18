from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.registry import DatasetRegistrationInput, DatasetRegistration, router


def valid_payload():
    return {
        "dataset_key": "idrid.original.v1",
        "display_name": "IDRiD original disease grading",
        "source_uri": "https://zenodo.org/records/17219542",
        "license_id": "cc-by-4.0",
        "checksum_sha256": "a" * 64,
        "record_count": 516,
        "is_synthetic": False,
        "schema_version": "ophtha.fundus.v1",
        "source_accessed_at": datetime(2026, 12, 18, tzinfo=timezone.utc),
    }


def test_registry_accepts_provenance_and_normalizes_checksum():
    payload = valid_payload()
    payload["checksum_sha256"] = "A" * 64
    model = DatasetRegistrationInput.model_validate(payload)
    assert model.checksum_sha256 == "a" * 64
    assert model.record_count == 516
    assert model.is_synthetic is False


def test_registry_rejects_malformed_checksum():
    payload = valid_payload()
    payload["checksum_sha256"] = "not-a-hash"
    with pytest.raises(ValidationError):
        DatasetRegistrationInput.model_validate(payload)


def test_registry_requires_timezone_aware_source_timestamp():
    payload = valid_payload()
    payload["source_accessed_at"] = datetime(2026, 12, 18)
    with pytest.raises(ValidationError):
        DatasetRegistrationInput.model_validate(payload)


def test_registry_is_append_only_and_exposes_only_list_and_create_routes():
    paths = {(route.path, tuple(sorted(route.methods or []))) for route in router.routes}
    assert ("/api/registry/datasets", ("GET",)) in paths
    assert ("/api/registry/datasets", ("POST",)) in paths
    assert not any(method in {"PUT", "PATCH", "DELETE"} for _, methods in paths for method in methods)
    assert DatasetRegistration.__tablename__ == "dataset_registry"

def test_registry_rejects_non_http_source():
    payload = valid_payload()
    payload["source_uri"] = "file:///etc/passwd"
    with pytest.raises(ValidationError):
        DatasetRegistrationInput.model_validate(payload)
