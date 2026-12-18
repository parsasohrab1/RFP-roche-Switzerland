"""Generate explicitly synthetic, clinically inspired development data.

The conditional distributions are illustrative assumptions, not estimates from patients.
Never use this dataset to claim clinical performance or clinical validity.
"""
from pathlib import Path
import argparse

import numpy as np
import pandas as pd


def generate(n_records: int = 1200, seed: int = 42) -> pd.DataFrame:
    if n_records < 100:
        raise ValueError("n_records must be at least 100")
    rng = np.random.default_rng(seed)
    n_patients = max(60, int(round(n_records / 1.35)))
    patient_ids = np.array([f"SYN-P-{i:05d}" for i in range(n_patients)])
    visit_counts = np.ones(n_patients, dtype=int)
    extra = n_records - n_patients
    if extra > 0:
        visit_counts[rng.choice(n_patients, size=extra, replace=True)] += 1
    patient_index = np.repeat(np.arange(n_patients), visit_counts)
    patient_index = patient_index[:n_records]
    n = len(patient_index)

    patient_site = rng.choice(["SITE-A", "SITE-B", "SITE-C"], n_patients, p=[0.38, 0.34, 0.28])
    patient_age = rng.choice(["18-39", "40-59", "60-79", "80+"], n_patients, p=[0.08, 0.32, 0.48, 0.12])
    patient_sex = rng.choice(["F", "M", "U"], n_patients, p=[0.51, 0.47, 0.02])

    # Synthetic target prevalence is illustrative and intentionally disclosed.
    diagnoses = rng.choice(
        ["DME", "DR", "NO_DR", "OTHER"],
        size=n_patients,
        p=[0.25, 0.30, 0.30, 0.15],
    )
    diagnosis = diagnoses[patient_index]
    site = patient_site[patient_index]
    age_band = patient_age[patient_index]
    sex = patient_sex[patient_index]

    modality_probs = {
        "DME": [0.78, 0.15, 0.07],
        "DR": [0.42, 0.48, 0.10],
        "NO_DR": [0.18, 0.62, 0.20],
        "OTHER": [0.25, 0.35, 0.40],
    }
    modality_names = np.array(["OCT", "FUNDUS", "CLINICAL"])
    modality = np.array([rng.choice(modality_names, p=modality_probs[d]) for d in diagnosis])
    laterality = rng.choice(["L", "R", "BILATERAL"], n, p=[0.43, 0.43, 0.14])

    acuity_mean = pd.Series(diagnosis).map({
        "DME": 0.48, "DR": 0.58, "NO_DR": 0.78, "OTHER": 0.62
    }).to_numpy()
    visual_acuity = np.clip(rng.normal(acuity_mean, 0.13), 0.05, 1.0)

    thickness_mean = pd.Series(diagnosis).map({
        "DME": 390.0, "DR": 305.0, "NO_DR": 275.0, "OTHER": 295.0
    }).to_numpy()
    thickness = rng.normal(thickness_mean, 48.0)
    # OCT is more likely to have a recorded central thickness measurement.
    thickness_observed = (modality == "OCT") & (rng.random(n) >= 0.12)
    central_subfield_thickness = np.where(thickness_observed, thickness, np.nan)

    followup_days = rng.choice([30, 60, 90, 180, 365, np.nan], n,
                               p=[0.10, 0.10, 0.25, 0.20, 0.20, 0.15])
    visual_acuity[rng.random(n) < 0.06] = np.nan

    frame = pd.DataFrame({
        "record_id": [f"SYN-{i:05d}" for i in range(n)],
        "patient_id": [patient_ids[i] for i in patient_index],
        "site_id": site,
        "age_band": age_band,
        "sex": sex,
        "diagnosis_code": diagnosis,
        "modality": modality,
        "laterality": laterality,
        "visual_acuity": visual_acuity,
        "central_subfield_thickness": central_subfield_thickness,
        "followup_days": followup_days,
        "is_synthetic": True,
    })
    return frame


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--records", type=int, default=1200)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    output_dir = Path(__file__).resolve().parents[1] / "data" / "processed"
    output_dir.mkdir(parents=True, exist_ok=True)
    frame = generate(args.records, args.seed)
    output = output_dir / "synthetic_cohort.csv"
    frame.to_csv(output, index=False)
    print(f"Wrote {len(frame)} synthetic records for {frame['patient_id'].nunique()} patients to {output}")


if __name__ == "__main__":
    main()
