# OphthaBridge AI — Performance Evaluation Report

**Evaluation snapshot:** 2026-12-18  
**Branch:** `main`  
**Dataset:** IDRiD diabetic-retinopathy disease grading (real public images; not synthetic)  
**Purpose:** Research baseline only. Not clinically validated and not for clinical use.

> **Metric withdrawal (2026-12-18):** The previously reported 103-image holdout metrics are withdrawn. A reproducibility check found that the IDRiD importer used basename-only image paths; test images whose basenames overlapped the training split could reuse the already-written training image bytes. The advanced workflow detected 103 exact train/test hash overlaps and stopped. The importer has been corrected to namespace image files by split and shard. Do not cite the prior holdout Accuracy, Balanced Accuracy, Macro-F1, MAE or RMSE as valid performance until a clean rerun completes with zero cross-split hash overlap. Training-only CV values are also provisional pending the corrected full run.

## 1. Data actually used

The committed IDRiD manifest records 516 real images retrieved from the Hugging Face mirror of IDRiD, with the original IEEE DataPort source recorded. The official split contains 413 training images and 103 test images. The images were extracted in the training workflow workspace; image bytes are not committed to Git. The metadata marks `is_synthetic=False`.

The source metadata does not provide usable patient or site identifiers. Patient-grouped and site-grouped validation are therefore unavailable.

## 2. Previously reported holdout results — withdrawn

The numerical holdout values in the historical artifacts below are retained for audit traceability only and are **not valid performance results**. The image-path collision described above invalidates the previous test-image evaluation. The corrected workflow must regenerate all metrics from split-namespaced image files and verify zero exact-image hash overlap before any new result is reported.

## 2A. Historical values (do not cite; withdrawn)

| Model | Training-only CV Macro-F1 | Holdout Accuracy | Balanced Accuracy | Macro-F1 | Ordinal MAE* | Ordinal RMSE* |
|---|---:|---:|---:|---:|---:|---:|
| Pixel Logistic Regression baseline | Not reported | 0.2136 | 0.2040 | 0.1563 | 1.4660 | 1.8034 |
| HOG + LinearSVC | 0.3098 | 0.2136 | 0.2040 | 0.1563 | 1.4660 | 1.8034 |
| Ordinal HOG + LinearSVC | 0.3095 | 0.2136 | 0.2040 | 0.1563 | 1.4660 | 1.8034 |
| Fundus Feature Fusion + SVC | 0.3345 | 0.2136 | 0.2040 | 0.1563 | 1.4660 | 1.8034 |

Historical percentages (withdrawn): Accuracy **21.36%**, balanced accuracy **20.40%**, Macro-F1 **15.63%**. These values must not be used in proposals, publications, or product claims.

The feature-fusion model used 4,429 features. Its selected parameters were linear SVC, C=0.1, gamma='scale'. Training-only 3-fold CV fold Macro-F1 values were 0.3223, 0.3596 and 0.3217 (mean 0.3345; standard deviation 0.0217).

HOG + LinearSVC selected C=0.01; ordinal HOG + LinearSVC selected C=0.01.

## 3. Interpretation

Model selection improved the cross-validation Macro-F1 relative to the reported holdout Macro-F1, but did **not** improve measured performance on the official test split. All three feature-based experiments report exactly the same holdout predictions as the pixel baseline (prediction agreement = 1.0). This must be treated as a diagnostic warning, not as evidence of successful optimization.

The test split is small and imbalanced. The official holdout has also been used for earlier baseline comparisons, so it is not a pristine external validation cohort. The holdout must not be used for further tuning.

## 4. Historical ordinal MAE and RMSE — withdrawn

Because the five DR grades have a defined severity order, ordinal MAE and RMSE can be reported as **secondary descriptive metrics** by encoding grades 0–4 and comparing predicted versus reference grade indices. Calculated from the committed 103-image holdout confusion matrix:

- Ordinal MAE: **1.4660 grades**
- Ordinal RMSE: **1.8034 grades**

*These values assume equally spaced grade indices; that assumption is not a clinical utility function. They must not replace the primary classification metrics (Accuracy, Balanced Accuracy, Macro-F1, per-class sensitivity/precision/F1 and confusion matrix). The same values apply to the listed model families because their holdout prediction arrays were identical (agreement = 1.0).

## 5. Historical per-class holdout results — withdrawn

| Grade | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| No DR | 34 | 0.0000 | 0.0000 | 0.0000 |
| Mild DR | 5 | 0.0000 | 0.0000 | 0.0000 |
| Moderate DR | 32 | 0.2391 | 0.3438 | 0.2821 |
| Severe DR | 19 | 0.2593 | 0.3684 | 0.3043 |
| Proliferative DR | 13 | 0.1429 | 0.3077 | 0.1951 |

The historical run failed to identify No-DR or Mild-DR cases, but the holdout image mapping was contaminated; this observation is not a valid estimate of model sensitivity.


## 6A. Original-source integrity audit — evaluation blocked

The original Zenodo source archive was downloaded and its MD5 verified against the expected value. The official archive contains 413 training images and 103 test images, with matching label-row counts. The source-level audit found one exact SHA-256 image match across the official partitions:

| Record | Split | Retinopathy grade | DME grade |
|---|---|---:|---:|
| test:IDRiD_064 | test | 3 | 0 |
| train:IDRiD_118 | train | 0 | 0 |

Both records resolve to the same image-byte SHA-256:

`505330878f4d4186a71b8001570100b82b6b05cb431e81e2c259d8c584314708`

The verified source archive is `B. Disease Grading.zip` from Zenodo record `17219542`; expected and calculated archive MD5 are both `b9239a4b956021a1cf0225522f11f58f`. The two records have a conflicting retinopathy grade and matching DME grade. This is an integrity exception in the official archive itself, not only a mirror-import issue.

The workflow stopped before training-only CV and V2 evaluation. The duplicate audit was uploaded successfully as artifact `idrid-train-test-duplicate-audit` in [GitHub Actions run 50243961998](https://github.com/parsasohrab1/RFP-roche-Switzerland/actions/runs/50243961998). The artifact was inspected and its two-row evidence has been committed to:
- `reports/idrid-source-integrity-audit.json`
- `reports/idrid-source-integrity-audit.csv`

**Decision:** do not silently deduplicate, relabel, move, or exclude either record. Obtain a written clarification or corrected release from the dataset owner, or formally exclude IDRiD from model performance claims under a pre-specified protocol. Until then, no holdout metric or V2 performance claim is valid. Historical numerical results in this report remain withdrawn and must not be used in proposals, publications or product claims.

## 7. Validation limitations and next work

- Patient/site grouped validation: unavailable because source identifiers are absent.
- External cohort validation: not performed.
- Probability calibration, prospective testing and subgroup fairness analysis: not performed.
- Clinical validation or diagnostic use: not authorized.
- Re-run all holdout evaluation after the importer fix; require zero unexplained exact-image hash overlap; inspect the duplicate audit, verify label consistency and image-to-label mapping, and document any pre-specified exclusion before publishing metrics.
- Investigate why earlier feature-based models reproduced baseline predictions; verify image-to-label mapping, preprocessing, class encoding, prediction arrays and saved model/report provenance.
- Any further model selection must use training-only nested/grouped validation where valid group identifiers exist. Obtain a new independently licensed external cohort for final evaluation; do not tune on the existing official holdout.

## 8. Source artifacts in this repository

- `data/processed/idrid_manifest.json`
- `data/processed/idrid_metadata.csv`
- `reports/idrid-baseline-metrics.json`
- `reports/idrid-hog-svm-metrics.json`
- `reports/idrid-ordinal-svm-metrics.json`
- `reports/idrid-fundus-feature-fusion-cv.json`
- `reports/idrid-baseline-summary.md`
- `.github/workflows/idrid-image-baseline.yml`

All numeric values above are transcribed from the committed evaluation artifacts. No additional metrics have been inferred or fabricated.


## 9. Reproducible synthetic benchmark provenance

The CI benchmark pipeline now emits two downloadable evidence files:
- `artifacts/model_comparison.json`: model diagnostics and validation-mode outputs.
- `artifacts/model_run_manifest.json`: dataset SHA-256, source-code commit, UTC execution timestamp, Python/platform details, model names, validation-mode availability and evidence tier.

The benchmark labels metrics `synthetic_only` only when every row is explicitly marked synthetic. Otherwise it labels the run `unverified_dataset`; it does not infer a real-world or clinical evidence tier from the filename. Random train/test split metrics are named diagnostic random-split metrics and are not represented as verified held-out validation. Grouped CV remains unavailable when reliable patient/site grouping identifiers are absent.

CI uploads these files as the `synthetic-model-benchmark-evidence` artifact for 30 days. These artifacts support pipeline reproducibility only; they do not resolve the IDRiD source-level duplicate conflict or create clinical evidence.
