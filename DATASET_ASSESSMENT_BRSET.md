# Independent Dataset Assessment for OphthaBridge

**Assessment date:** 2026-12-18  
**Decision:** BRSET is the preferred next external-validation candidate, subject to credentialed access, data-use approval, and a pre-registered analysis plan. No dataset has been downloaded or used in model evaluation as part of this assessment.

## 1. Recommended primary candidate: BRSET

Official record: https://physionet.org/content/brazilian-ophthalmological/1.0.2/  
DOI: https://doi.org/10.13026/mysn-8b26

Why it is suitable:
- 16,266 fundus images from 8,524 patients.
- Data collected across three ophthalmology centers in São Paulo, Brazil.
- Images from Nikon NF505 and Canon CR-2 cameras.
- Patient-level identifier (patient_id) and eye metadata are included in labels.csv.
- A retinal specialist labeled the images; diabetic-retinopathy labels include ICDR grades 0–4 and Scottish grading.
- Image-quality labels (focus, illumination, field, artifacts) and camera metadata support pre-specified quality/device analyses.
- Images are reported as anonymized and the study had UNIFESP IRB approval.

Access and governance:
- This is not an unrestricted direct-download dataset. PhysioNet requires credentialed-user status, CITI Data or Specimens Only Research training, and a signed Data Use Agreement.
- Access conditions and the PhysioNet Credentialed Health Data License 1.5.0 must be reviewed by the responsible institution before access.
- Do not copy images, patient-level metadata, or the access-controlled dataset into this public GitHub repository.
- Do not assume that research access authorizes commercial use, redistribution, or cross-border processing. Obtain written institutional/legal confirmation for the intended purpose.

Official access page states these requirements: https://physionet.org/content/brazilian-ophthalmological/1.0.2/

**Important purpose limitation:** the current PhysioNet Credentialed Health Data License 1.5.0 states that the licensee may use the data solely for lawful scientific research and no other purpose. Therefore, do not treat BRSET access as authorization for commercial product development, commercial benchmarking, customer demonstrations, or sales/marketing claims. Before any use connected to a commercial Roche proposal or product, obtain written confirmation from PhysioNet/data-rights holders and institutional legal counsel that the precise activity is permitted; if not, use a separately licensed cohort. A credentialed login and signed DUA do not by themselves establish commercial-use permission. See the [license text](https://www.physionet.org/content/brazilian-ophthalmological/view-license/1.0.2/).

## 2. Dataset-specific validation design

BRSET is independent of IDRiD by source and geography, but its three centers are all in São Paulo. It is therefore an external cohort, not a global multi-country validation.

Before inference:
1. Obtain credentialed access and institutional authorization.
2. Review the data dictionary and actual release files; confirm patient ID uniqueness, label completeness, image-to-row mapping, and version.
3. Freeze the OphthaBridge code, model weights, preprocessing, class mapping, and thresholds. Record commit SHA and SHA-256 hashes.
4. Define the eligible image cohort and exclusions without inspecting model predictions.
5. Create patient-grouped analysis partitions. Keep both eyes/images from each patient together. If site identifiers are available and approved for use, add a site-held-out analysis; do not infer a site identifier if it is not present.
6. Map ICDR 0–4 to the five pre-specified severity classes. Preserve the dataset's exact grade definitions, including grade 4 post-laser status; document any clinically approved mapping differences before unblinding.
7. Keep BRSET fully external: no training, feature selection, threshold tuning, or calibration fitting on its evaluation partition.

## 3. Pre-specified endpoints

Primary endpoint: macro-F1 over the five ICDR classes, with patient-clustered 95% confidence intervals.

Secondary endpoints:
- Per-class sensitivity, specificity, precision, F1, and support.
- Confusion matrix, balanced accuracy, and accuracy.
- One-vs-rest AUROC/AUPRC where class support permits.
- Calibration metrics only if the locked model emits interpretable probabilities.
- Abstention and ungradable-image rates, including performance among non-abstained images.
- Performance stratified by camera, image-quality labels, age band, sex, and site where fields are complete and subgroup sizes are adequate.
- Patient-level sensitivity analyses to account for paired eyes/images.

Use bootstrap resampling at the patient level, not the image level. Report missingness and denominators for every endpoint. Do not claim fairness or subgroup equivalence from underpowered strata.

## 4. Secondary dataset candidates and limitations

### MFIDDR
Repository: https://github.com/mfiddr/MFIDDR

The dataset README reports 4,344 patients and 34,452 images, four-field images from both eyes, five DR grades, and filenames containing patient/eye/field-like identifiers. This could support patient-grouped multi-view analysis. However, the public README does not clearly state a dataset license or commercial-use permission. Full data access is linked externally. Treat it as permission-pending and do not download/use for the project until the authors provide written terms and the institutional data-governance review approves it.

### MESSIDOR
Official page: https://www.adcis.net/en/third-party/messidor/

The original dataset contains 1,200 images from three ophthalmology departments, with expert grades. The provider restricts use to research and education, prohibits copying/redistribution and unauthorized commercial use, and limits use to recipients who obtained the dataset directly from the provider. Patient identifiers have been discarded. It is useful for supplementary research only if the license and intended use are compatible; the available department grouping does not substitute for patient-level grouping.

### MESSIDOR-2
Official page: https://www.adcis.net/en/third-party/messidor2/

It contains 874 examinations / 1,748 images and image-pairing information, but the official dataset does not include DR ground-truth annotations. Access is by request, and the license prohibits copying, redistribution, and unauthorized commercial use. Third-party labels must be separately assessed and cannot be represented as official MESSIDOR-2 ground truth.

### OIA-DDR
Repository: https://github.com/nkicsl/DDR-dataset

The repository describes a large DR classification/lesion dataset and states CC BY-NC-SA 4.0 for dataset materials. Commercial use requires prior written permission. The reviewed public description does not establish a reliable patient-level identifier for grouped validation. Do not select it as the primary independent patient-level test cohort without verifying identifiers and provenance.

## 5. Go / no-go decision

**GO for protocol preparation:** BRSET is the best identified candidate because it has patient IDs, specialist DR grades, quality labels, and camera metadata.

**NO-GO for model evaluation until:** credentialed access, CITI training, signed DUA, institutional/legal approval, release-version verification, patient-grouping verification, and the locked statistical analysis plan are complete.

No BRSET or other external-cohort performance result is claimed in this repository yet.

## 6. Sources reviewed

- PhysioNet BRSET v1.0.2 record and access conditions: https://physionet.org/content/brazilian-ophthalmological/1.0.2/
- BRSET original publication: https://doi.org/10.1371/journal.pdig.0000454
- MFIDDR project repository: https://github.com/mfiddr/MFIDDR
- MESSIDOR provider terms and dataset description: https://www.adcis.net/en/third-party/messidor/
- MESSIDOR-2 provider terms and dataset description: https://www.adcis.net/en/third-party/messidor2/
- OIA-DDR repository and dataset license: https://github.com/nkicsl/DDR-dataset
