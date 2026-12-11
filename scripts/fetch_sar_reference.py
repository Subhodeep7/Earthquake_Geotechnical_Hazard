"""Download only compact observed SAR data, not multi-GB model outputs."""
import hashlib
import json
from pathlib import Path
import zipfile
import requests

metadata = json.loads(Path('data/catalogs/4tu_api.json').read_text())
out = Path('data/raw/broerse_2022')
out.mkdir(parents=True, exist_ok=True)
records = []
for f in metadata['files']:
    if f['name'] not in ('README.txt', 'SAR_displacements.zip'):
        continue
    path = out / f['name']
    if path.exists():
        payload = path.read_bytes()
    else:
        r = requests.get(f['download_url'], timeout=45)
        r.raise_for_status()
        payload = r.content
    assert len(payload) == f['size']
    assert hashlib.md5(payload).hexdigest() == f['computed_md5']
    path.write_bytes(payload)
    records.append({**f, 'sha256': hashlib.sha256(payload).hexdigest()})
(out/'provenance.json').write_text(json.dumps({'doi':metadata['doi'],
    'license':metadata['license'], 'files':records},indent=2),encoding='utf-8')
with zipfile.ZipFile(out/'SAR_displacements.zip') as z:
    print(z.namelist())
    for name in z.namelist():
        if 'readme' in name.lower() and not name.startswith('__MACOSX'):
            print(z.read(name).decode(errors='replace'))
