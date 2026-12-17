from pathlib import Path
import requests,pandas as pd
# Public aggregate indicators, not patient-level data.
INDICATORS=["SP.DYN.LE00.IN","SH.XPD.CHEX.GD.ZS","SH.MED.PHYS.ZS"]
rows=[]
for code in INDICATORS:
 url=f"https://api.worldbank.org/v2/country/all/indicator/{code}?format=json&per_page=20000"
 response=requests.get(url,timeout=45);response.raise_for_status();payload=response.json()
 if len(payload)>1 and payload[1]:
  for item in payload[1]:
   rows.append({"country":item.get("country",{}).get("value"),"iso3":item.get("countryiso3code"),"indicator":code,"year":item.get("date"),"value":item.get("value"),"source_url":url})
out=Path(__file__).resolve().parents[1]/"data"/"open";out.mkdir(parents=True,exist_ok=True)
pd.DataFrame(rows).to_csv(out/"world_bank_health_indicators.csv",index=False)
print(f"Downloaded {len(rows)} aggregate observations. These are not ophthalmology patient records.")
