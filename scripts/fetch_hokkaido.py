"""Acquire official GSI inventory and observed InSAR, with bounded downloads."""
import hashlib
import json
from pathlib import Path
import requests

out=Path('data/raw/hokkaido_gsi');out.mkdir(parents=True,exist_ok=True)
urls={
 'Iburi2018_houkai.zip':'https://gisstar.gsi.go.jp/research_SGDAS/Iburi2018_houkai.zip',
 'Iburi2018_jisuberi.zip':'https://gisstar.gsi.go.jp/research_SGDAS/Iburi2018_jisuberi.zip',
 **{f'p{track}.insar_unwrap.tif':f'https://research-opendata.gsi.go.jp/tech_data/2025-008-C/data/sar/insar/p{track}.insar_unwrap.tif' for track in ('018','116','122')}
}
records=[]
for name,url in urls.items():
    path=out/name
    if not path.exists():
        with requests.get(url,stream=True,timeout=(20,60)) as r:
            r.raise_for_status()
            total=0;tmp=path.with_suffix(path.suffix+'.part')
            with tmp.open('wb') as f:
                for chunk in r.iter_content(1024*1024):
                    total+=len(chunk)
                    if total>100_000_000:raise ValueError('Download cap exceeded')
                    f.write(chunk)
            tmp.replace(path)
    rec={'name':name,'url':url,'bytes':path.stat().st_size,
         'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    records.append(rec);print(json.dumps(rec),flush=True)
(out/'provenance.json').write_text(json.dumps({'provider':'Geospatial Information Authority of Japan',
    'files':records,'terms':'https://www.gsi.go.jp/kikakuchousei/kikakuchousei40182.html',
    'deformation_citation':'https://doi.org/10.1186/s40623-019-1042-6',
    'inventory_citation':'https://doi.org/10.57499/JOURNAL_135_06',
    'inventory_source':'https://gisstar.gsi.go.jp/research_SGDAS/Inventory.html'},indent=2))
