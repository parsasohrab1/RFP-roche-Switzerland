# OphthaBridge AI — Roche Ophtha Innovation Challenge 2026

**Track:** Optimising Data & Real-World Data Ecosystems (up to CHF 50,000; subject to Roche approval).  
**Status:** Prototype foundation / proposal development. Not a clinically validated medical device.

OphthaBridge AI is a privacy-first ophthalmology data quality, interoperability and longitudinal evidence platform. It standardises retinal imaging and clinical data, identifies missing/inconsistent records, and generates traceable cohort-level RWE. It does not replace ophthalmologists or independently diagnose DME.

## Scope
- FastAPI backend and responsive browser UI.
- Synthetic data generator clearly labelled as synthetic.
- Reproducible ingestion adapters for public research datasets and open health indicators.
- Data quality, cohort coverage and missingness analytics.
- Baseline ML pipeline with reproducible evaluation.
- Model cards, dataset provenance, limitations and audit trail.

## Data sources
- IDRiD: https://idrid.grand-challenge.org/Data/ (516 graded fundus images; annotations; CC BY 4.0 as stated by dataset host). Download under dataset terms; no images redistributed here.
- WHO Global Health Observatory API: https://www.who.int/data/gho/info/gho-odata-api
- World Bank API: https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api-documentation
- Synthetic records are generated locally and never represented as patient data.

## Run
```bash
pip install -r requirements.txt
python scripts/generate_synthetic.py
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000. API docs: /docs.

## Train and compare research models
```bash
python scripts/benchmark_models.py --input data/processed/synthetic_cohort.csv
# Compatibility entry point:
python scripts/train_baseline.py --input data/processed/synthetic_cohort.csv
```
The unified benchmark compares Logistic Regression, Random Forest and Extra Trees, plus XGBoost when installed. It reports AUROC, AUPRC, threshold-specific sensitivity/specificity, balanced accuracy, F1, MCC, Brier score and confusion matrices. Patient/site GroupKFold is run only when complete grouping identifiers exist. Random holdout values are explicitly diagnostic, not independent validation. Research demonstration only; never use outputs for diagnosis, treatment, triage or patient-level decisions.

## Coverage optimisation
Coverage is measured as completeness of required fields and modality availability, stratified by site and subgroup. The system reports denominators and missingness; it never fabricates values to inflate coverage. Imputation is confined to model-development experiments and separately flagged.

## Governance
No identifiable patient data belongs in this public repository. Use only data with documented lawful access, consent/waiver where required, data-use permissions and de-identification. Before clinical deployment: ethics approval, DPIA, DPA, security review, prospective validation and applicable regulatory assessment.

## Challenge fit
Roche's 2026 call seeks scalable solutions for standardised capture, interoperability and actionable insights in ophthalmology RWD. PDF proposal and 2-minute video due 31 December 2026. Official call: https://www.roche.com/stories/ophthalmology-network/ophtha-innovation-challenge

## Current maturity
The repository includes an automated original-source IDRiD ingestion and model-evaluation workflow. The Zenodo archive checksum and expected 413/103 split counts have been verified. The original archive itself contains one exact image hash across the training and test partitions, so model evaluation is deliberately blocked while the affected records and labels are audited. No new V2 performance result is available. This is still a research prototype, not a clinically validated medical device.

## IDRiD fundus image experiments — evidence status

**All previously published IDRiD holdout metrics are withdrawn.** An earlier mirror-derived audit identified an exact image-byte match between a training record and a test record with conflicting labels. The subsequent original-source check independently confirmed one exact image hash across the official train/test partitions. The source-level audit workflow is now configured to record both records and their expert CSV labels; until that audit is reviewed and a corrected source release or documented exclusion is available, there are no valid holdout performance figures to report.

Historical metric JSON files are retained only for audit traceability and must not be interpreted as current performance. The training workflow is also not a clinical validation study. See [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md) for the documented conflict, audit evidence and release criteria.


## Product maturity and next-stage roadmap

- [Product maturity assessment and release gates](PRODUCT_MATURITY_ROADMAP.md)\n- [Dataset registry API and governance guide](DATASET_REGISTRY.md)
- [Research cohort builder API and governance guide](COHORT_BUILDER.md)
- [Model registry, evidence tiers and model-card API](MODEL_REGISTRY.md)
- [Research algorithm update and evaluation gates](ALGORITHM_UPDATE.md)
- Aggregate quality profiling is available at /api/quality in the research dashboard. It reports dataset-level missingness, duplicate rows/identifiers and configured numeric range checks; it does not expose row-level patient data.

## External validation planning

- [External validation protocol](EXTERNAL_VALIDATION_PROTOCOL.md)
- [Independent dataset assessment (BRSET)](DATASET_ASSESSMENT_BRSET.md)

These documents are planning artifacts only. No external cohort has been evaluated; BRSET access remains subject to credentialing, CITI training, DUA, and institutional approval.

- [External cohort manifest validator](EXTERNAL_MANIFEST_VALIDATOR.md) — metadata-only integrity checks and patient-level split-leakage guard; no external dataset is bundled.
