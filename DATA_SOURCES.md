# Data sources and provenance

## Public real-world/open data
1. **IDRiD** — https://idrid.grand-challenge.org/Data/  
   516 fundus images with expert image-level DR/DME grading and a subset with lesion masks. Dataset host states CC BY 4.0. Obtain through the official linked repository, retain attribution and inspect the exact terms for each component. This repository does not redistribute images. Image-level DME grading is not an OCT-confirmed diagnosis and must not be used as a clinical label substitute.
2. **World Bank Indicators API** — https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api-documentation  
   Aggregate country/year indicators for contextual health-system analysis only.
3. **WHO GHO OData API** — https://www.who.int/data/gho/info/gho-odata-api  
   Aggregate health indicators; check indicator metadata/licence and API terms.

## Download
Run `python scripts/fetch_open_data.py` for aggregate World Bank indicators. Download IDRiD manually from its official host; store it outside Git or in approved private storage. Do not commit raw images or patient data.

## Synthetic data
`scripts/generate_synthetic.py` generates 1,200 simulated cohort rows. All rows carry `is_synthetic=True`. They are software test fixtures, not clinical evidence.

## Data governance
For every future hospital dataset, record legal basis, consent/waiver, DUA, controller/processor roles, data minimisation, de-identification method, retention, access log and approved storage region before ingestion.
