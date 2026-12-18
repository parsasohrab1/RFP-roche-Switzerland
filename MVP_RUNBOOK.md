# OphthaBridge MVP Runbook

## 1. Public-data preparation
IDRiD is distributed through the official project page and IEEE DataPort. Download the Disease Grading archive under its applicable access/terms, then run:
python scripts/prepare_idrid.py --archive /path/to/IDRiD_Disease_Grading.zip
The script extracts tabular labels and creates data/processed/idrid_metadata.csv plus a provenance manifest. It does not infer patient identifiers.

## 2. WHO and World Bank
python scripts/fetch_who_data.py
python scripts/fetch_open_data.py
WHO endpoint is configurable with WHO_GHO_BASE_URL because WHO is migrating its legacy GHO OData service. Inspect data/open/who_fetch_status.json; a failed/retired endpoint must not be interpreted as zero observations.

## 3. Coverage and model comparison
python scripts/coverage_report.py --input data/processed/idrid_metadata.csv
python scripts/generate_synthetic.py
python scripts/benchmark_models.py --input data/processed/synthetic_cohort.csv
Coverage is descriptive only. Missing values are not filled or deleted by the coverage utility. The benchmark reports patient/site group validation as NOT_AVAILABLE when trustworthy group keys are missing. IDRiD's public grading metadata does not establish patient-level or multi-site grouping, so random holdout metrics are development diagnostics only.

## 4. Local run
pip install -r requirements.txt
uvicorn app.main:app --reload
For PostgreSQL: docker compose up --build. Change all sample credentials/secrets before any deployment. Bootstrap first admin only with ALLOW_BOOTSTRAP_ADMIN=true; turn it off immediately after first account creation. API docs at /docs.

## 5. Security configuration

- Local development may omit JWT_SECRET; the application generates an ephemeral secret and existing tokens become invalid after restart.
- For any production-mode deployment set APP_ENV=production and provide JWT_SECRET with at least 32 bytes of cryptographically random material through the deployment secret manager. Startup fails if the secret is missing or too short.
- Keep JWT_SECRET and DATABASE_URL out of source control and logs. Rotate secrets through a controlled deployment procedure.
- Set ALLOW_BOOTSTRAP_ADMIN=true only for the initial administrator creation, then immediately remove or disable it.
- Use HTTPS at the trusted reverse proxy, restrict database network access, and complete threat modelling, backup/restore testing, privacy review and penetration testing before a real institutional pilot.

## 6. PDF draft
python scripts/build_submission_pdf.py
Output: artifacts/Roche_OphthaBridge_Submission_Draft.pdf

## Limitations
Research MVP only; no clinical deployment, no validated diagnosis, no certified medical device status, no production security review, no real patient cohort. Public aggregate WHO/World Bank indicators are contextual and must never be merged as patient-level labels.
