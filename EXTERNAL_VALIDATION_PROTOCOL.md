# OphthaBridge AI — External Validation Protocol (Draft)

**Status:** Protocol proposal for a future, independently governed validation study.  
**Current evidence:** IDRiD public-dataset experimentation only; not clinical validation and not a diagnostic claim.

## 1. Purpose and decision question

Evaluate whether a locked OphthaBridge image-analysis model generalizes to an independent retinal-image cohort and whether its outputs are sufficiently reliable for a clinician-supervised research workflow. The study must not be used to support autonomous diagnosis or treatment decisions.

## 2. Preconditions before enrolling data

- Obtain written data-use permission, ethics/IRB determination, and institutional data-governance approval.
- Confirm lawful basis, permitted geography, retention period, data controller/processor roles, and cross-border transfer restrictions.
- Define intended use, target population, camera/device types, image-quality requirements, and exclusions before data access.
- Freeze source code, model weights, preprocessing, thresholds, class mapping, and inference environment; record commit SHA and artifact hashes.
- Ensure the external cohort has no overlap with IDRiD training or prior evaluation images.
- Establish an independent clinical adjudication panel and a documented disagreement-resolution procedure.

## 3. Cohort and reference standard

Include consecutive or otherwise prospectively defined eligible retinal fundus examinations from the intended-use population. Record site, patient-level grouping key (pseudonymized), eye, visit, camera/device, image quality, and acquisition date where permitted. Do not place direct identifiers in the ML workspace.

The reference standard should use a pre-specified diabetic-retinopathy grading scale aligned to the model's label ontology. Prefer two independent qualified graders with masked assessment and adjudication for disagreements. Document grader qualifications, masking, adjudication, ungradable-image handling, and label mapping. Do not silently collapse classes after seeing model results.

## 4. Data partitioning and leakage prevention

- Split by patient, never by image. Keep both eyes and repeat visits from one patient in a single partition.
- Where multiple sites exist, reserve at least one site as a site-held-out analysis; report site-level performance separately.
- Keep a locked external test set inaccessible to model developers until the model and analysis plan are frozen.
- Do not use the external test set for feature selection, threshold tuning, calibration fitting, or model selection.
- Maintain a data manifest with pseudonymous patient/group ID, image ID, site, device, label, quality status, and partition; store the linkage key separately under institutional control.

## 5. Endpoints

Pre-register one primary endpoint suitable for the intended use (for example, macro-averaged F1 across the pre-defined severity classes). Also report:
- Per-class sensitivity, specificity, precision, F1, and support.
- Confusion matrix, balanced accuracy, macro-F1, and overall accuracy.
- One-vs-rest AUROC and AUPRC where statistically meaningful.
- Calibration (reliability plots, Brier score, calibration slope/intercept) if probabilistic outputs are produced.
- Abstention/uncertain-output rate and performance among non-abstained cases.
- Ungradable-image detection and image-quality-stratified performance.
- 95% confidence intervals, preferably patient-clustered bootstrap intervals.
- Pre-specified subgroup analyses by site, camera/device, age band and sex where lawfully collected and sufficiently powered.

Avoid interpreting accuracy alone as clinical utility. Report denominators and missingness for every metric.

## 6. Statistical analysis

Publish a signed statistical analysis plan before opening the locked test set. Define sample-size rationale and precision targets for the primary endpoint and clinically important class sensitivities. Use patient-level resampling for confidence intervals. Handle class imbalance transparently; do not report only weighted averages. Treat underpowered subgroup results as descriptive and avoid unsupported fairness conclusions.

## 7. Safety and workflow evaluation

The system must display that results are research/decision-support outputs requiring clinician review. Evaluate failure modes including low-quality images, out-of-distribution devices, class ambiguity, missing metadata, and network/service failures. Define an abstention pathway and ensure no output is silently converted into a definitive diagnosis. Clinical workflow testing should be supervised and separate from model-performance validation.

## 8. Reporting and release gates

A validation report must include protocol deviations, cohort flow, patient/site/device distribution, label agreement, all pre-specified metrics with confidence intervals, calibration, abstention, subgroup limitations, and error review. Release to a pilot only after independent clinical review, privacy/security approval, risk assessment, and sign-off by the participating institution.

## 9. Current limitations and next actions

The current IDRiD experiments used the official 413/103 train/test split. The 103-image holdout has already been used for comparisons and must not be reused for further tuning. Previously reported holdout metrics have been withdrawn after an exact-image hash conflict with inconsistent labels was found across the split. No numeric holdout performance should be cited until the original-source image-to-label mapping is independently reconciled. These experiments do not support clinical use.


Next actions: identify a legally accessible independent cohort; agree labels and patient/site grouping; obtain approvals; freeze a candidate model; pre-register the protocol and analysis plan; then conduct external evaluation. Until then, describe OphthaBridge as a research prototype only.
