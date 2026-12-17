# IDRiD image baseline — evaluation report

> Research baseline only. Not clinically validated and not for clinical use.

- Dataset: IDRiD disease-grading (Hugging Face mirror; original dataset attribution retained)
- Official split: 413 train / 103 test
- Images loaded: 413 train / 103 test
- Model: StandardScaler + class-weighted multinomial LogisticRegression
- Input: RGB fundus resized to 64×64 and flattened

| Metric | Result |
|---|---:|
| Accuracy | 0.2136 |
| Balanced accuracy | 0.2040 |
| Macro-F1 | 0.1563 |

## Per-class results

| Class | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| No DR | 0.0000 | 0.0000 | 0.0000 | 34 |
| Mild DR | 0.0000 | 0.0000 | 0.0000 | 5 |
| Moderate DR | 0.2391 | 0.3438 | 0.2821 | 32 |
| Severe DR | 0.2593 | 0.3684 | 0.3043 | 19 |
| Proliferative DR | 0.1429 | 0.3077 | 0.1951 | 13 |

## Decision

**This baseline is not adequate.** It failed to identify No DR and Mild DR cases on the holdout. It is retained only as a reproducible reference point; the next development step is a feature-based and transfer-learning comparison.

## Limitations

- No patient/site identifiers are present, so grouped patient-level validation is unavailable.
- No external cohort validation, calibration, prospective testing or subgroup fairness analysis.
- Small public dataset and imbalanced classes.
- No clinical use or diagnostic claims are supported by this experiment.
