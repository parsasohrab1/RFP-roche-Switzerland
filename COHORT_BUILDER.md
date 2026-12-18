# Research Cohort Builder

## Purpose
The Cohort Builder creates reproducible, versioned research cohort definitions over approved local processed CSV files. It returns aggregate counts and completeness only; it never returns patient-level rows.

## API

- `GET /api/cohorts` — list saved cohort definitions (admin, clinician, analyst, viewer).
- `POST /api/cohorts` — create an immutable cohort definition (admin, clinician, analyst).
- `GET /api/cohorts/{cohort_key}/preview` — recompute aggregate preview (admin, clinician, analyst, viewer).

### Example request

```json
{
  "cohort_key": "dme.oct.followup90.v1",
  "display_name": "DME OCT cohort with follow-up",
  "dataset_file": "synthetic_cohort.csv",
  "definition_version": "1.0.0",
  "criteria": [
    {"field": "diagnosis_code", "operator": "eq", "value": "DME"},
    {"field": "modality", "operator": "eq", "value": "OCT"},
    {"field": "followup_days", "operator": "gte", "value": 90}
  ]
}
```

## Supported fields and operators

| Field | Type | Operators |
|---|---|---|
| diagnosis_code, modality, site_id, age_band, laterality | categorical | eq, in |
| followup_days, visual_acuity, central_subfield_thickness | numeric | gte, lte, between |

Identifiers and arbitrary columns are not accepted as filter fields. A criterion referencing a field absent from the selected dataset is rejected.

## Privacy and governance controls

- Only a basename of an existing CSV under `data/processed` can be selected; path traversal is rejected.
- Cohort definitions are append-only and keyed uniquely. A changed definition requires a new key/version.
- Only allowlisted fields can be used in criteria.
- Responses contain aggregate counts and field completeness, never row-level records.
- Cohorts with fewer than five matching records have their matching count, match fraction and completeness values suppressed.
- No cohort definition should include direct identifiers or free-text clinical notes.
- This is a research prototype. The five-record suppression rule is a basic disclosure control, not a substitute for institutional disclosure review, differential privacy, ethics approval or a data-use agreement.
- Do not use the generated cohorts for diagnosis, treatment, triage or patient-level decisions.

## Known limitations

- The current prototype reads local processed CSV files and is not connected to EHR, PACS or an institutional data warehouse.
- Cohort definitions are stored in the configured SQL database; production deployments require PostgreSQL migrations, backups, access monitoring and formal schema/version governance.
- The prototype does not yet support temporal event logic, visit-window joins, multi-table relationships or external site federation.
