# Business Requirements Specification — OphthaBridge AI

## Business problem
Ophthalmology real-world data are fragmented across imaging devices, EHRs, registries and clinic workflows. Inconsistent coding, incomplete follow-up and missing provenance make cross-site evidence generation slow and unreliable.

## Users
Ophthalmologists, retina specialists, clinical research coordinators, hospital data/IT teams, epidemiologists, RWE analysts and data governance officers.

## Objective
Deliver a vendor-neutral, auditable platform that improves completeness, consistency, traceability and reuse of ophthalmology data for approved quality-improvement and research workflows.

## In scope
1. Standardised ingestion of tabular clinical records and dataset manifests.
2. Dataset-level completeness and coverage dashboards.
3. Duplicate, invalid, out-of-range and conflicting-value detection.
4. Longitudinal cohort construction with explicit provenance.
5. Export of aggregate, de-identified research tables.
6. Reproducible baseline analytics and model evaluation.

## Out of scope
Autonomous DME diagnosis/treatment; replacing OCT/fundus interpretation; live EHR/PACS connection without agreement; identifiable data in public cloud/repository; claims of clinical effectiveness before validation.

## Pilot success measures (targets; baseline to be established)
- Required-field completeness improvement >=15 percentage points without synthetic value insertion.
- Duplicate detection precision/recall on adjudicated cases.
- 100% of imported records carry source, timestamp, transformation version and licence/access metadata.
- Site-level missingness and modality coverage visible for pilot cohorts.
- User task completion and time-to-cohort-generation measured before/after.
- Zero unapproved identifiable data.

## Stakeholders and dependencies
Pilot clinic/hospital, retina clinicians, DPO, EHR/PACS vendor, ethics committee, patient representative and technical team. Hospital partnership is not yet confirmed.

## Risks
Data access/licensing, inconsistent coding, biased cohorts, domain shift, missing labels, privacy, interoperability and regulatory classification.

## Sustainability
Potential institution-hosted subscription or implementation services, subject to procurement and regulatory review. Grant support funds pilot/public-health value; no guaranteed commercial return is assumed.
