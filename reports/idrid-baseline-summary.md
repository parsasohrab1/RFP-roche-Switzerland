# IDRiD image-model evaluation — corrected status

> Research-only experiments. No model in this repository is clinically validated or intended for diagnosis or treatment decisions.

## Data-integrity correction

The previously published official-holdout metrics in this report are **withdrawn and must not be cited**. A basename-only image-path collision in the earlier import pipeline caused records from the two partitions to resolve to reused image bytes. The historical JSON report records this finding and marks its holdout metrics invalid.

The replacement importer now retrieves the original IDRiD disease-grading archive, verifies its published archive checksum, preserves split-qualified image filenames, checks label/image correspondence, and fails closed on exact train/test image-hash overlap. The new evaluation workflow must complete successfully before any replacement results are reported.

## Historical training-only experiment (not a current performance claim)

An earlier fundus-feature-fusion experiment reported a training-only 3-fold stratified CV macro-F1 of 0.3345 (fold values: 0.3223, 0.3596, 0.3217). This is a historical exploratory result from the prior pipeline, not a verified result from the corrected original-archive import and not evidence of clinical performance.

## Current evaluation protocol

- Re-import the original archive and verify source checksum, official 413/103 partition counts, label mapping, and exact image hashes.
- Select candidate models using stratified cross-validation on the training partition only.
- Report fold-level macro-F1 and dispersion for every candidate; do not select or tune using the official holdout.
- Treat the official holdout as previously exposed diagnostic data only. It is not independent validation.
- Do not claim patient-level generalization: patient identifiers are not supplied in the current dataset metadata.
- Require an independent external cohort and prospective clinical evaluation before making generalization or clinical-readiness claims.

## Status

The corrected evaluation workflow has been triggered, but the latest observed run has not produced job steps or artifacts yet. Consequently, no corrected v1-versus-v2 comparison or new performance metrics are available at this time.
