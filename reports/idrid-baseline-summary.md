# IDRiD image models — evaluation report

> Research experiments only. Not clinically validated and not for clinical use.

## Pixel logistic-regression baseline
- Accuracy: 0.2136
- Balanced accuracy: 0.2040
- Macro-F1: 0.1563

## HOG + LinearSVC
- Training-only 3-fold CV macro-F1: 0.3098
- Holdout accuracy: 0.2136
- Holdout balanced accuracy: 0.2040
- Holdout macro-F1: 0.1563
- Prediction agreement with pixel baseline: 1.0
- Identical predictions to pixel baseline: True

## Ordinal HOG + LinearSVC
- Training-only 3-fold CV macro-F1: 0.3095
- Holdout accuracy: 0.2136
- Holdout balanced accuracy: 0.2040
- Holdout macro-F1: 0.1563
- Prediction agreement with pixel baseline: 1.0

## Fundus feature-fusion SVC (training-only model selection; one-time official holdout evaluation)
- Features: 4429
- Best parameters: {'svc__C': 0.1, 'svc__gamma': 'scale', 'svc__kernel': 'linear'}
- 3-fold CV macro-F1: 0.3345
- Fold macro-F1: [0.3223116405397891, 0.35958709651031107, 0.32166630754866044]
- Holdout accuracy: 0.2136
- Holdout balanced accuracy: 0.2040
- Holdout macro-F1: 0.1563
- Official holdout evaluated once after training-only model selection; not used for tuning.

## HOG/SVM selected parameters
- {'svm__C': 0.01}

## Validation limitations
- Official holdout contains 103 images; dataset is small and imbalanced.
- Patient/site identifiers are absent, so grouped validation is unavailable.
- No external cohort, calibration, prospective or subgroup fairness validation.
- The same official holdout has been used for earlier baseline comparisons; this is not an external validation cohort.
- Neither experiment is approved or intended for clinical diagnosis.

Metrics are reported as measured. No improvement claim is made unless supported by the holdout results.