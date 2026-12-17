# External Cohort Manifest Validator

This tool prepares OphthaBridge for a future, authorized external-cohort evaluation. It validates a **normalized metadata-only CSV** and never opens fundus images.

## Required CSV schema

| Column | Meaning |
|---|---|
| `image_id` | Unique image identifier from the authorized source |
| `patient_id` | Stable patient grouping key |
| `camera` | Source camera/device category |
| `icdr_grade` | Integer grade represented as text: 0, 1, 2, 3, or 4 |
| `split` | `train`, `validation`, `test`, or `external_test` |

This is an internal normalized schema, **not a claim that the source dataset uses these exact column names**. Map the source data dictionary to this schema only after reviewing the approved release and label definitions. Do not invent missing patient IDs, camera values, or labels.

## Run

```bash
python scripts/validate_external_manifest.py --manifest /secure/path/normalized_manifest.csv
```

Optional JSON summary:

```bash
python scripts/validate_external_manifest.py --manifest /secure/path/normalized_manifest.csv --output reports/external_manifest_summary.json
```

The validator rejects missing required fields, empty identifiers, duplicate image IDs, missing camera values, ICDR grades outside 0–4, unsupported split names, and patients appearing in more than one split. The output contains aggregate counts only, not row-level identifiers.

## Governance and interpretation

- Run only on data obtained under the applicable credentialing, training, DUA, and institutional approvals.
- Keep source images and patient-level metadata outside this public repository.
- The script does not authenticate access, verify source provenance, adjudicate clinical labels, or establish that a dataset license permits a particular use.
- A valid manifest is a data-integrity check, **not** external validation, model performance evidence, clinical validation, or regulatory clearance.
- Freeze model weights, preprocessing, thresholds, class mapping, and analysis plan before any external test inference.
