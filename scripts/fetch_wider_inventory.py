"""Acquire explicitly public Palu inventory files from DANS; skip restricted files."""
import hashlib
import json
from pathlib import Path
import requests

metadata=json.loads(Path('data/catalogs/dans_inventory.json').read_text())['data']['latestVersion']
out=Path('data/raw/dans_palu');out.mkdir(parents=True,exist_ok=True)
records=[]
for entry in metadata['files']:
    f=entry['dataFile']
    folder=entry.get('directoryLabel','')
    selected=(folder.endswith('/2018_Palu') and f['filename'] in ('Coseismic_C.mif','Coseismic_C.mid')) or (folder=='inventories/Sulawesi_Kasiguncu_Palu_earthquakes/Study_area' and f['filename'] in ('study_area.mif','study_area.mid'))
    if not selected:
        continue
    if entry.get('restricted', True):
        raise ValueError('Selected file restricted; no download attempted')
    url=f"https://phys-techsciences.datastations.nl/api/access/datafile/{f['id']}"
    path=out/f['filename']
    if path.exists():
        payload=path.read_bytes()
    else:
        r=requests.get(url,timeout=40);r.raise_for_status();payload=r.content
    assert len(payload)==f['filesize']
    checksum=f['checksum']
    assert hashlib.new(checksum['type'].lower().replace('-',''),payload).hexdigest()==checksum['value']
    path.write_bytes(payload)
    records.append({'name':f['filename'],'url':url,'sha256':hashlib.sha256(payload).hexdigest()})
(out/'provenance.json').write_text(json.dumps({'doi':'10.17026/dans-26p-urya','license':metadata.get('license'),'files':records},indent=2))
print(json.dumps(records,indent=2))
print((out/'Coseismic_C.mif').read_text()[:900])
