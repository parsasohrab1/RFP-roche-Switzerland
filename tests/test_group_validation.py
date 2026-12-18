import numpy as np

from app.group_validation import make_grouped_folds


def test_stratified_group_folds_are_disjoint_and_cover_all_rows():
    groups = np.repeat([f"patient-{i}" for i in range(25)], 4)
    y = np.tile([0, 0, 1, 1], 25)
    folds, status = make_grouped_folds(y, groups)
    assert status["status"] == "AVAILABLE"
    assert status["fold_count"] == 5
    assert status["group_disjoint"] is True
    covered = []
    for train_idx, test_idx in folds:
        assert set(groups[train_idx]).isdisjoint(set(groups[test_idx]))
        assert set(np.unique(y[train_idx])) == {0, 1}
        assert set(np.unique(y[test_idx])) == {0, 1}
        covered.extend(test_idx.tolist())
    assert sorted(covered) == list(range(len(y)))


def test_group_validation_rejects_too_few_groups():
    folds, status = make_grouped_folds([0, 1, 0, 1], ["a", "a", "b", "b"])
    assert folds is None
    assert status["status"] == "NOT_AVAILABLE"
    assert "At least 5" in status["reason"]


def test_group_validation_rejects_missing_identifiers():
    folds, status = make_grouped_folds([0, 1, 0, 1, 0, 1], ["a", "b", None, "d", "e", "f"])
    assert folds is None
    assert status["status"] == "NOT_AVAILABLE"
    assert status["missing_group_rows"] == 1


def test_group_validation_rejects_single_class_target():
    folds, status = make_grouped_folds([0] * 10, [f"g{i}" for i in range(10)])
    assert folds is None
    assert "exactly two classes" in status["reason"]
