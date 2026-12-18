import pandas as pd

from scripts.generate_synthetic import generate


def test_synthetic_generator_is_reproducible():
    first = generate(n_records=600, seed=7)
    second = generate(n_records=600, seed=7)
    pd.testing.assert_frame_equal(first, second)


def test_synthetic_generator_has_patient_grouping_and_label_consistency():
    frame = generate(n_records=900, seed=11)
    assert frame["patient_id"].nunique() < len(frame)
    assert frame.groupby("patient_id")["diagnosis_code"].nunique().max() == 1
    assert frame.groupby("patient_id")["site_id"].nunique().max() == 1
    assert frame["is_synthetic"].all()


def test_synthetic_clinical_features_have_documented_directional_signal():
    frame = generate(n_records=5000, seed=19)
    medians = frame.groupby("diagnosis_code")["central_subfield_thickness"].median()
    acuity = frame.groupby("diagnosis_code")["visual_acuity"].median()
    assert medians["DME"] > medians["NO_DR"]
    assert acuity["DME"] < acuity["NO_DR"]
