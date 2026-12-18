# Model Registry — OphthaBridge AI

## Purpose
The Model Registry records reproducible model-card metadata and the evidence tier associated with each model version. It stores no model binaries and no patient-level observations.

## API
- `GET /api/models` — list model cards for admin, clinician, analyst and viewer roles.
- `POST /api/models` — register a model card; admin role only.
- Entries are append-only by convention: each version is a separate card. The API does not expose update or delete operations.

## Required provenance
Every card records a model key/version, task, algorithm, dataset key and SHA-256, source-code commit, evaluation protocol, split strategy, metrics, limitations and registering account. Artifact SHA-256 and evidence URI are optional for non-verified tiers.

## Evidence tiers
| Status | Meaning | Permitted interpretation |
|---|---|---|
| `draft` | Model metadata exists; evaluation not claimed. | No performance claim. |
| `synthetic_only` | Evaluation uses a clearly named synthetic dataset. | Software/pipeline smoke test only. |
| `cross_validation_only` | Internal resampling evidence only. | Not a held-out or external result. |
| `held_out_evidence_recorded` | A held-out evaluation is declared with metrics, dataset hash, protocol, split and evidence URI. | Research evidence; independent verification is not implied. |
| `external_validation_evidence_recorded` | External-cohort evaluation is declared with the same evidence fields. | External research evidence; not clinical validation. |
| `blocked` | Evaluation is blocked by a known integrity or governance issue. | No performance metrics may be published. |

Evidence-recorded statuses mean only that required metadata fields are present. They do **not** mean the platform independently authenticated the report, dataset, authorship, clinical validity or regulatory conformity. A reviewer workflow and independent evidence checks remain future work.

## API example
```json
{
  "model_key": "retina.dme.baseline",
  "version": "0.1.0",
  "task": "research classification",
  "algorithm": "logistic regression",
  "dataset_key": "synthetic_retina_v1",
  "dataset_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "code_commit": "abcdef1234567",
  "evaluation_protocol": "synthetic development benchmark",
  "split_strategy": "patient-level fixed seed split",
  "metrics": {"auroc": 0.71},
  "validation_status": "synthetic_only",
  "limitations": "Synthetic-only results; no clinical interpretation."
}
```

## Current project-specific restriction
The official IDRiD archive audit found an exact image-byte match across the official training and test partitions, with conflicting grade labels. Until the source owner clarifies the conflict or an approved protocol formally excludes the affected records, IDRiD holdout performance remains blocked. Do not register an IDRiD result as `held_out_evidence_recorded` based solely on a metrics file. Use `blocked` with an empty metrics object for that experiment.

## Security and clinical boundary
- No patient IDs, images, model weights or row-level data are accepted by these endpoints.
- Only administrators may register model cards; read access requires authentication.
- All entries generate audit events.
- All responses explicitly state `clinical_use: false`.
- Model status is research evidence metadata, not SaMD clearance, clinical validation, or approval to diagnose, triage or treat.
