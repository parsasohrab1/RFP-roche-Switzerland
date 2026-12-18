"""Research-only model selection policy."""
import numpy as np


def select_research_candidate(validation):
    """Select a research-only candidate using patient-grouped CV AUROC."""
    patient = validation.get("patient_level", {})
    if patient.get("status") != "AVAILABLE":
        return {
            "status": "NOT_SELECTED",
            "reason": "Patient-grouped validation is unavailable; random or site-only results cannot substitute.",
            "clinical_use": False,
        }
    scores = patient.get("scores", {})
    eligible = [
        (name, values.get("roc_auc"))
        for name, values in scores.items()
        if isinstance(values, dict)
        and isinstance(values.get("roc_auc"), (int, float))
        and np.isfinite(values["roc_auc"])
    ]
    if not eligible:
        return {
            "status": "NOT_SELECTED",
            "reason": "No candidate has a finite patient-grouped AUROC.",
            "clinical_use": False,
        }
    name, score = max(eligible, key=lambda item: item[1])
    return {
        "status": "RESEARCH_CANDIDATE_ONLY",
        "model": name,
        "selection_metric": "mean patient-grouped GroupKFold AUROC",
        "selection_score": float(score),
        "eligible_candidates": len(eligible),
        "clinical_use": False,
        "warning": "Selection on synthetic or internal data is not clinical validation or deployment authorization.",
    }
