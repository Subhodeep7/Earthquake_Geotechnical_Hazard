"""Fetch a small, independently published Palu landslide-domain reference."""
import hashlib
import json
from pathlib import Path
import requests

metadata = json.loads(Path('data/catalogs/figshare_palu.json').read_text())
out = Path('data/raw/watkinson_2019')
out.mkdir(parents=True, exist_ok=True)
records = []
for f in metadata['files']:
    if f['name'] not in ('README.txt', 'Landslide_domains.kmz'):
        continue
    path = out / f['name']
    if not path.exists():
        response = requests.get(f['download_url'], timeout=45)
        response.raise_for_status()
        payload = response.content
    else:
        payload = path.read_bytes()
    assert len(payload) == f['size'], 'Size mismatch'
    assert hashlib.md5(payload).hexdigest() == f['computed_md5'], 'Repository checksum mismatch'
    path.write_bytes(payload)
    records.append({'name': f['name'], 'url': f['download_url'], 'bytes': len(payload),
                    'sha256': hashlib.sha256(payload).hexdigest()})
(out / 'provenance.json').write_text(json.dumps({
    'article_doi': metadata.get('doi'), 'license': metadata['license'],
    'authors': metadata['authors'], 'files': records,
    'role': 'Independent mapped landslide domains; not a complete regional inventory or negative sampling mask.'
}, indent=2), encoding='utf-8')
print(json.dumps(records, indent=2))
