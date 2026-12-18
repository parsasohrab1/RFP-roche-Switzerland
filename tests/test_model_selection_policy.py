from scripts.benchmark_models import select_research_candidate


def test_candidate_selection_requires_patient_grouped_validation():
    result = select_research_candidate({
        "patient_level": {"status": "NOT_AVAILABLE"},
        "site_level": {"status": "AVAILABLE", "scores": {"RF": {"roc_auc": 0.99}}},
    })
    assert result["status"] == "NOT_SELECTED"
    assert result["clinical_use"] is False


def test_candidate_selection_uses_highest_patient_grouped_auc_only():
    result = select_research_candidate({
        "patient_level": {
            "status": "AVAILABLE",
            "scores": {
                "LogisticRegression": {"roc_auc": 0.71},
                "RandomForest": {"roc_auc": 0.76},
                "ExtraTrees": {"roc_auc": 0.74},
                "XGBoost": {"roc_auc": None},
            },
        },
    })
    assert result["status"] == "RESEARCH_CANDIDATE_ONLY"
    assert result["model"] == "RandomForest"
    assert result["selection_score"] == 0.76
    assert result["clinical_use"] is False
