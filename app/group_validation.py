"""Leakage-resistant grouped validation utilities for research benchmarks."""
from __future__ import annotations

import numpy as np
from sklearn.model_selection import StratifiedGroupKFold


def make_grouped_folds(y, groups, n_splits: int = 5):
    """Return stratified, group-disjoint folds or a transparent NOT_AVAILABLE result."""
    y = np.asarray(y)
    groups = np.asarray(groups, dtype=object)
    if len(y) != len(groups) or len(y) == 0:
        return None, {"status": "NOT_AVAILABLE", "reason": "Target/group length mismatch or empty input."}
    missing = np.asarray([value is None or (isinstance(value, float) and np.isnan(value)) for value in groups])
    if missing.any():
        return None, {"status": "NOT_AVAILABLE", "reason": "Grouping identifiers contain missing values.", "missing_group_rows": int(missing.sum())}
    unique_groups = np.unique(groups)
    if len(unique_groups) < n_splits:
        return None, {"status": "NOT_AVAILABLE", "reason": f"At least {n_splits} distinct groups are required; found {len(unique_groups)}.", "groups": int(len(unique_groups))}
    if len(np.unique(y)) != 2:
        return None, {"status": "NOT_AVAILABLE", "reason": "Binary target must contain exactly two classes."}
    splitter = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=42)
    folds = list(splitter.split(np.zeros(len(y)), y, groups))
    for fold_no, (train_idx, test_idx) in enumerate(folds, start=1):
        if len(np.unique(y[train_idx])) != 2 or len(np.unique(y[test_idx])) != 2:
            return None, {"status": "NOT_AVAILABLE", "reason": f"Fold {fold_no} does not contain both target classes.", "groups": int(len(unique_groups))}
        if set(groups[train_idx]).intersection(set(groups[test_idx])):
            return None, {"status": "NOT_AVAILABLE", "reason": f"Group leakage detected in fold {fold_no}.", "groups": int(len(unique_groups))}
    return folds, {
        "status": "AVAILABLE",
        "groups": int(len(unique_groups)),
        "fold_count": len(folds),
        "group_disjoint": True,
        "stratified": True,
    }
