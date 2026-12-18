# Software Requirements Specification — OphthaBridge AI

## Architecture
FastAPI REST backend, SQLite local demo (PostgreSQL for deployment), responsive browser UI, ingestion scripts and reproducible ML pipeline.

## Functional requirements
- FR-01 Import CSV cohorts and validate schema.
- FR-02 Register source URL, licence, access date, cohort definition and checksum.
- FR-03 Calculate field completeness, row coverage, modality coverage and subgroup missingness.
- FR-04 Detect duplicates and invalid values using configurable rules.
- FR-05 Keep synthetic and real records explicitly separated.
- FR-06 Expose aggregate metrics through API.
- FR-07 Export aggregate/de-identified outputs only.
- FR-08 Train/evaluate baseline models and save configuration/metrics.
- FR-09 Record audit events.
- FR-10 Provide dataset/model cards and limitations.
- FR-11 Maintain an append-only dataset registry containing source, licence, SHA-256, record count, synthetic provenance, schema version and source-access timestamp.
- FR-12 Restrict dataset registration to administrators; permit role-authorized users to view aggregate registry metadata; reject duplicate dataset keys.
- FR-13 Allow authorized research users to create immutable, versioned cohort definitions using allowlisted clinical/imaging fields and typed criteria.
- FR-14 Return aggregate-only cohort previews; suppress counts and completeness values for cohorts smaller than five records; never return patient-level rows.
- FR-15 Restrict cohort creation to admin, clinician and analyst roles; permit viewer role to read saved definitions and aggregate previews.
- FR-16 Maintain append-only model cards with dataset SHA-256, source-code commit, evaluation protocol, split strategy, metrics provenance, limitations and validation status.
- FR-17 Restrict model-card registration to administrators; permit authenticated research roles to read cards; prohibit patient-level data and model binaries in the registry.
- FR-18 Enforce evidence-tier constraints: synthetic-only, cross-validation-only, held-out evidence recorded, external-validation evidence recorded, draft and blocked; blocked cards cannot publish metrics.
- FR-19 Expose model registry at GET/POST /api/models; status labels must explicitly disclaim independent verification and clinical approval.

## Non-functional requirements
Security: no public patient-data upload; secrets via environment. Privacy: data minimisation and pseudonymisation. Reproducibility: fixed seeds, versioned schemas and manifests. Explainability: feature importance/calibration. Accessibility: responsive and keyboard operable. Invalid input must not be silently coerced.

## API
GET /api/health, /api/summary, /api/datasets, /api/coverage, /api/quality, /api/audit, /api/registry/datasets, /api/cohorts, /api/cohorts/{cohort_key}/preview, /api/models. POST /api/registry/datasets (admin only), POST /api/cohorts (admin/clinician/analyst). CSV ingestion remains disabled in public demo.

## Data model
Dataset(id,name,source_url,licence,access_date,provenance,synthetic_flag,checksum); Observation(record_id,cohort_id,site_id,visit_date,age_band,sex,diagnosis_code,modality,laterality,visual_acuity,central_subfield_thickness,treatment,followup_days,source_dataset); DatasetRegistration(dataset_key,display_name,source_uri,license_id,checksum_sha256,record_count,is_synthetic,schema_version,source_accessed_at,registered_at,registered_by); CohortDefinition(cohort_key,display_name,dataset_file,criteria,definition_version,created_by,created_at); QualityMetric(dataset_id,field_name,denominator,observed_count,missing_count,completeness,rule_version); AuditEvent(timestamp,actor,action,object_id,details).

## ML validation
Patient-level split where patient IDs exist; never split images from one patient across train/test. Report AUROC, AUPRC, sensitivity, specificity, calibration and confidence intervals as appropriate. IDRiD grading is not OCT-confirmed DME diagnosis.

## Acceptance
Synthetic generator runs deterministically; provenance retained; coverage reproducible; model training validates target and class balance; tests pass.
