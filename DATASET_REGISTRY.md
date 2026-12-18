# Dataset Registry — Operator Guide

OphthaBridge AI's registry stores dataset-level provenance metadata only. It does not upload, copy, or expose patient-level rows or image files.

## API contract

- `GET /api/registry/datasets`: authenticated roles (admin, clinician, analyst, viewer).
- `POST /api/registry/datasets`: administrator only; creates a new registry entry.
- No update or delete endpoint is exposed. Corrected source material must receive a new `dataset_key` and a new registration.
- A duplicate `dataset_key` returns HTTP 409.
- Registration events are written to the audit log.

Required fields:
- `dataset_key`: stable, unique source/version identifier.
- `display_name`: human-readable dataset name.
- `source_uri`: absolute HTTP(S) source URL.
- `license_id`: source licence identifier, or `unknown` pending verification.
- `checksum_sha256`: SHA-256 of the registered source artifact or manifest.
- `record_count`: aggregate count only.
- `is_synthetic`: explicit synthetic-data provenance flag.
- `schema_version`: version of the normalized data contract.
- `source_accessed_at`: ISO-8601 timestamp with timezone.

## Example request

```bash
curl -X POST http://localhost:8000/api/registry/datasets \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "dataset_key": "idrid.original.v1",
    "display_name": "IDRiD original disease grading",
    "source_uri": "https://zenodo.org/records/17219542",
    "license_id": "verify-against-source",
    "checksum_sha256": "<64-character-sha256>",
    "record_count": 516,
    "is_synthetic": false,
    "schema_version": "ophtha.fundus.v1",
    "source_accessed_at": "2026-12-18T00:00:00Z"
  }'
```

Replace the checksum placeholder only with a checksum actually calculated from the exact source artifact being registered. The example is illustrative and must not be used to register an unverified dataset.

## Governance constraints

1. Do not put patient names, dates of birth, medical record numbers, image paths containing identifiers, or row-level data in registry fields.
2. Do not interpret a checksum as proof of data correctness; it proves byte-level identity only.
3. Verify source licence, permitted purpose, ethics/DUA conditions, and cross-border transfer requirements separately.
4. Use a new version key for changed data, labels, schemas, or transformations.
5. The registry is an Alpha capability. It has not yet been subjected to an independent security audit or institutional deployment review.
