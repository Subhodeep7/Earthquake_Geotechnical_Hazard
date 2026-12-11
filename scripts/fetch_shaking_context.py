"""Cache authoritative USGS event metadata for a separate context analysis."""
import json,hashlib
from pathlib import Path
import requests
p=Path('data/raw/hokkaido_shaking');p.mkdir(parents=True,exist_ok=True)
url='https://earthquake.usgs.gov/earthquakes/feed/v1.0/detail/us2000h8ty.geojson';dest=p/'event.geojson'
if not dest.exists():
    r=requests.get(url,timeout=45);r.raise_for_status();d=r.json();assert d['id']=='us2000h8ty';dest.write_bytes(r.content)
d=json.loads(dest.read_text());products=d['properties']['products'].get('shakemap',[])
items=[{'source':v['source'],'code':v['code'],'updateTime':v['updateTime'],'preferredWeight':v.get('preferredWeight'),
        'properties':v['properties'],'contents':{k:x for k,x in v['contents'].items() if k.endswith(('grid.xml','uncertainty.xml'))}} for v in products]
(p/'available_products.json').write_text(json.dumps({'metadata_url':url,'metadata_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'products':items},indent=2))
print(json.dumps(items,indent=2))
