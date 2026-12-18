"""Inspect the public Zenodo IDRiD grading archive before replacing the current mirror."""
from pathlib import Path
import json
import requests
from zipfile import ZipFile

record_id = "17219542"
headers = {"User-Agent": "IDRiD-research-data-validation/1.0"}
response = requests.get(f"https://zenodo.org/api/records/{record_id}", headers=headers, timeout=(20, 60))
response.raise_for_status()
record = response.json()
files = record.get("files", [])
print(json.dumps({
    "record_id": record_id,
    "title": record.get("metadata", {}).get("title"),
    "license": record.get("metadata", {}).get("license", {}).get("id"),
    "files": [{"key": f.get("key"), "size": f.get("size"), "checksum": f.get("checksum"), "links": f.get("links")} for f in files],
}, indent=2))
target = next((f for f in files if f.get("key") == "B. Disease Grading.zip"), None)
if target is None:
    raise RuntimeError("Zenodo record does not contain B. Disease Grading.zip")
archive = Path("/tmp/idrid-disease-grading.zip")
with requests.get(target["links"]["self"], headers=headers, stream=True, timeout=(30, 300)) as r:
    r.raise_for_status()
    with archive.open("wb") as out:
        for chunk in r.iter_content(8 * 1024 * 1024):
            if chunk:
                out.write(chunk)
print("ARCHIVE_BYTES", archive.stat().st_size)
with ZipFile(archive) as zf:
    entries = [{"name": i.filename, "size": i.file_size} for i in zf.infolist()]
    print("ZIP_ENTRIES", json.dumps(entries, indent=2))
