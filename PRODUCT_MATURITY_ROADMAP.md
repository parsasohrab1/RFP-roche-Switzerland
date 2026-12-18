# OphthaBridge AI — Product Maturity Assessment and Evolution Plan

**Assessment snapshot:** 18 December 2026  
**Product status:** Alpha research prototype / proposal-stage demonstrator  
**Formal TRL:** Not asserted. No independent site pilot, clinical validation, or production deployment has been completed.

## 1. Product definition

OphthaBridge AI is a vendor-neutral ophthalmology data quality, interoperability and real-world evidence (RWE) platform. Its primary value is to make datasets more complete, consistent, traceable and reusable for institution-approved research and quality-improvement workflows. The product is not an autonomous diagnostic system and does not currently provide clinical decision support.

## 2. Current implemented capability

| Product capability | Current implementation | Maturity / evidence boundary |
|---|---|---|
| Dataset ingestion | Offline public-data adapters and IDRiD import workflow | Research data only; source integrity investigation remains open |
| Provenance | Dataset manifest, source references, shard checksums and synthetic flag | Manifest exists; original Zenodo archive MD5 verified; exact duplicate image hash across official train/test; conflicting retinopathy grades (test IDRiD_064 = 3, train IDRiD_118 = 0); model evaluation blocked; audit committed |
| Data quality | Aggregate completeness, missingness, duplicate identifier/row and configured numeric range checks | Exposed through /api/quality; unit-tested, not yet validated against adjudicated hospital records |
| Dataset registry | Append-only SQL registry for dataset key, source, licence, SHA-256, record count, synthetic flag, schema version and access timestamp | Admin-only registration; role-protected aggregate listing; duplicate keys rejected; no patient-level data or file upload |
| Cohort coverage | Aggregate field coverage API and dashboard | Descriptive only; no imputation or missing-value fabrication |\n| Cohort Builder | Immutable versioned definitions, allowlisted typed criteria, aggregate preview, small-cell suppression and authenticated dashboard | API and dashboard implemented; local processed CSV only; no temporal joins or institution federation |
| Synthetic demonstration | Deterministic 1,200-row synthetic cohort with explicit is_synthetic marker | Software testing/demo only; never evidence of clinical performance |
| Image ML research | IDRiD baseline and feature experiments with reproducible workflow | Holdout metrics withdrawn; source archive contains one exact cross-split duplicate with conflicting labels; no valid current performance claim |
| External validation | BRSET assessment and pre-specified protocol | Planning only; credentialed access, DUA and purpose rights required; no cohort evaluated |
| Identity and access | JWT authentication, database-backed roles, admin bootstrap, audit events | Production secret enforcement and password length policy added; still needs security testing and deployment review |
| User interface | Responsive research dashboard with dataset quality, coverage, registry and authenticated cohort builder | Prototype; no usability study or accessibility audit |
| Deployment | Docker / PostgreSQL path and local runbook | Development deployment only; no hardened production environment |

## 3. Product modules to evolve

### A. Data connectivity and ingestion
- Versioned adapters for EHR exports, OCT/fundus metadata, registry tables and approved public datasets.
- Explicit schema mapping and terminology mapping; preserve original values alongside normalized values.
- Dataset registration with licence, lawful basis, source, checksum, extraction timestamp, transformation version and retention rule.
- Quarantine invalid or ambiguous records; never silently coerce or overwrite source data.

### B. Data quality and trust
- Configurable, versioned rules by modality, site and cohort.
- Duplicate detection using record identifiers and image hashes, with review queues rather than automatic deletion.
- Missingness, range, consistency, temporal plausibility and cross-field checks.
- Rule-level numerator/denominator, severity, affected count, source provenance and remediation owner.
- Human adjudication and signed resolution history for critical data conflicts.

### C. Cohort builder and RWE workspace
- Cohort definitions with inclusion/exclusion criteria, index date and follow-up windows.
- Longitudinal visit linkage only where approved pseudonymous keys exist.
- Reproducible cohort snapshots and query versioning.
- Aggregate-only exports with small-cell suppression and disclosure review.
- Clear separation between public, synthetic, de-identified and identifiable data environments.

### D. Research AI workbench
- Model registry with dataset lineage, code commit, preprocessing, configuration, weights and evaluation report hashes.
- Locked train/validation/test partitions; patient-level grouping where valid identifiers exist.
- Pre-registered endpoints, confidence intervals, class-wise metrics, calibration and abstention.
- Drift and image-quality monitoring; out-of-distribution warnings.
- Human review and explicit non-diagnostic messaging. No clinical deployment until intended-use and regulatory requirements are assessed.

### E. Governance and operations
- Tenant/site isolation, least-privilege RBAC and auditable access.
- Key management, secrets rotation, encrypted transport/storage, backup/restore drills and incident response.
- DPIA/DPA, ethics determination, data-use agreements, retention/deletion controls and cross-border transfer review.
- Observability: service health, ingestion failures, data-quality trends, model version and audit trail.
- Role-based workflows for clinician, data steward, analyst, administrator and auditor.

## 4. Release gates

| Gate | Required evidence | Exit decision |
|---|---|---|
| Gate 0 — Research alpha | Reproducible build, synthetic demo, documented limitations, tests and no fabricated metrics | Eligible for controlled technical demonstration |
| Gate 1 — Data-integrity MVP | Original IDRiD conflict resolved or formally excluded; checksum verification; schema/provenance checks; audit-ready quality rules | Eligible for data-engineering review |
| Gate 2 — Institution sandbox | Approved data access, isolated tenant, RBAC, threat model, DPIA/DPA/ethics determination, backup/restore evidence | Eligible for non-clinical institutional pilot |
| Gate 3 — Prospective research pilot | Clinician/data-steward workflow, adjudicated reference data, pre-registered analysis, usability and safety review | Eligible for research evaluation only |
| Gate 4 — Intended-use assessment | Independent clinical validation, risk management, quality system, cybersecurity and regulatory classification/authorization | Any clinical use only if all applicable approvals are obtained |

## 5. Immediate engineering priorities

1. Resolve the IDRiD original-source integrity exception. Zenodo archive checksum and official split counts are verified; one exact image hash occurs across train/test. The two-row audit is committed at reports/idrid-source-integrity-audit.csv/json. Obtain written source-owner clarification or a corrected source release, or formally exclude IDRiD from model evaluation. Do not repair labels by inference.
2. Add API tests for /api/quality, authentication and role boundaries; run dependency/security scanning and a threat model.
3. Complete dataset registry integration tests and connect it to immutable ingestion manifests.
4. Add configurable ophthalmology schema profiles for fundus, OCT and visit-level data; preserve modality-specific units and coding systems.
5. Cohort Builder is now implemented as an immutable, versioned, aggregate-only API with five-record suppression; add temporal criteria, multi-table joins and governed export controls before connecting any institution data.
6. Obtain a legally compatible independent cohort. BRSET is a candidate for scientific validation only under its access terms; do not assume commercial proposal use is permitted.
7. Conduct a supervised workflow pilot with a hospital data steward and retina clinician, using synthetic or specifically approved de-identified data first.

## 6. Claims that are currently prohibited

- Do not claim diagnostic accuracy, clinical effectiveness, reduced workload, improved patient outcomes or readiness for autonomous triage.
- Do not quote the withdrawn IDRiD holdout metrics.
- Do not describe synthetic records as real patients or synthetic tests as clinical validation.
- Do not claim GDPR, HIPAA, MDR, IVDR or other regulatory compliance solely because controls are documented.
- Do not claim interoperability with a live EHR/PACS until a real connector has been integrated and tested under an approved agreement.

## 7. Definition of a successful next-stage MVP

The next-stage MVP should demonstrate, on a governed non-production dataset, an end-to-end chain:

**Register source → validate provenance → ingest and map schema → run quality rules → review and resolve exceptions → define a cohort → generate aggregate RWE output → export a reproducible audit package.**

Acceptance evidence must include test results, rule denominators, exception adjudication, immutable version identifiers, role-based access tests, security review findings and a user-acceptance report. Model performance is a separate workstream and must not be used as a substitute for data-platform acceptance.
