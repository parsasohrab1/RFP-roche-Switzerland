# IDRiD data acquisition and governance

## Source
Original dataset: Porwal et al., Indian Diabetic Retinopathy Image Dataset (IDRiD), IEEE DataPort, DOI 10.21227/H25W98.
Official challenge data page: https://idrid.grand-challenge.org/Data/
Official IEEE DataPort: https://ieee-dataport.org/open-access/indian-diabetic-retinopathy-image-dataset-idrid

The workflow uses a publicly accessible CC-BY-4.0 mirror of the Disease Grading split to automate retrieval of the 516 image-level grading records:
https://huggingface.co/datasets/amin-nejad/idrid-disease-grading
The mirror is not the original dataset publisher. Cite Porwal et al. as dataset creator and the mirror as retrieval source. Verify current upstream license/terms before redistribution.

## Automated import
A GitHub Actions workflow downloads the dataset and commits only derived labels/metadata:
data/processed/idrid_metadata.csv
data/processed/idrid_manifest.json

Image binaries are intentionally not committed to GitHub: they are large research data and would bloat Git history. Obtain them from the official source or cited mirror.

## Important limits
- 516 images have image-level DR/DME grading; DME grade is based on hard exudates near the macula, not OCT-confirmed diagnosis.
- Public metadata does not establish patient-level or site-level group identifiers. Those evaluations remain unavailable unless valid group keys are obtained.
- Do not claim clinical validation or clinical readiness.
- Preserve missing values; do not fabricate patient/site IDs.
