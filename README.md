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

## Train baseline
```bash
python scripts/train_baseline.py --input data/processed/synthetic_cohort.csv
```
Research demonstration only. Do not use outputs for diagnosis, treatment, triage or patient-level decisions.

## Coverage optimisation
Coverage is measured as completeness of required fields and modality availability, stratified by site and subgroup. The system reports denominators and missingness; it never fabricates values to inflate coverage. Imputation is confined to model-development experiments and separately flagged.

## Governance
No identifiable patient data belongs in this public repository. Use only data with documented lawful access, consent/waiver where required, data-use permissions and de-identification. Before clinical deployment: ethics approval, DPIA, DPA, security review, prospective validation and applicable regulatory assessment.

## Challenge fit
Roche's 2026 call seeks scalable solutions for standardised capture, interoperability and actionable insights in ophthalmology RWD. PDF proposal and 2-minute video due 31 December 2026. Official call: https://www.roche.com/stories/ophthalmology-network/ophtha-innovation-challenge

## Current maturity
The repository now includes a reproducible public IDRiD ingestion and image-model evaluation workflow. The official split was imported (413 training / 103 test images), and pixel, HOG, ordinal-HOG and feature-fusion experiments completed in GitHub Actions. This is still a research prototype, not a clinically validated medical device.

## IDRiD fundus image experiments — measured results

All four model families were evaluated on the same official 103-image test split. The measured holdout results were:

| Experiment | Training-only CV macro-F1 (where applicable) | Holdout accuracy | Holdout balanced accuracy | Holdout macro-F1 |
|---|---:|---:|---:|---:|
| Flattened RGB + logistic regression | — | 0.2136 | 0.2040 | 0.1563 |
| HOG + LinearSVC | 0.3098 | 0.2136 | 0.2040 | 0.1563 |
| Ordinal HOG + LinearSVC | 0.3095 | 0.2136 | 0.2040 | 0.1563 |
| CLAHE/HOG + LBP + RGB feature-fusion SVC | 0.3345 | 0.2136 | 0.2040 | 0.1563 |

The HOG and ordinal-HOG models produced predictions identical to the pixel baseline on this holdout. The feature-fusion model's training-only CV score is higher, but its official holdout metrics did not improve. The no-DR and mild-DR classes had zero F1 on the holdout for the reported baseline predictions. Therefore, these experiments provide no evidence of useful grading performance.

**Validation boundary:** the official holdout has already been used for these comparisons. Do not use it for further hyperparameter tuning, threshold selection or model selection. The identical holdout metrics are a warning signal requiring independent replication, not a reason to claim model equivalence or clinical validity.

## Next validation requirements
1. Freeze these experiments and preserve the current results as a negative/limited baseline.
2. Obtain a separately governed external retinal-image cohort with compatible grading labels and documented image-use permissions.
3. Secure patient-level identifiers or reliable grouping metadata for leakage-resistant patient-level splits; site-level grouping is also needed for transportability assessment.
4. Predefine class-wise sensitivity, specificity, macro-F1, calibration, confidence intervals and referral/abstention criteria before evaluating the external cohort.
5. Perform subgroup and image-quality analyses, independent clinical adjudication, prospective workflow evaluation and regulatory/privacy review before any intended clinical use.

No diagnosis, triage, treatment or patient-level decision may be based on these models.


## External validation planning

- [External validation protocol](EXTERNAL_VALIDATION_PROTOCOL.md)
- [Independent dataset assessment (BRSET)](DATASET_ASSESSMENT_BRSET.md)

These documents are planning artifacts only. No external cohort has been evaluated; BRSET access remains subject to credentialing, CITI training, DUA, and institutional approval.

- [External cohort manifest validator](EXTERNAL_MANIFEST_VALIDATOR.md) — metadata-only integrity checks and patient-level split-leakage guard; no external dataset is bundled.
