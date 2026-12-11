"""One bounded public Overpass request for pre-event mapped roads."""
import json,hashlib,datetime
from pathlib import Path
import requests
p=Path('data/raw/hokkaido_osm');p.mkdir(parents=True,exist_ok=True)
q='[out:json][timeout:60][date:"2018-09-05T18:00:00Z"];way["highway"](42.577,141.825,42.915,142.125);out geom;'
dest=p/'roads_20180905.json'
if not dest.exists():
    r=requests.get('https://maps.mail.ru/osm/tools/overpass/api/interpreter',params={'data':q},headers={'User-Agent':'HokkaidoResearchPrototype/1.0'},timeout=90);r.raise_for_status()
    data=r.json()
    if data.get('remark'):raise RuntimeError(data['remark'])
    assert len(data['elements'])>0
    dest.write_bytes(r.content)
data=json.loads(dest.read_text())
(p/'provenance.json').write_text(json.dumps({'query':q,'url':'https://maps.mail.ru/osm/tools/overpass/api/interpreter',
    'snapshot':'2018-09-05T18:00:00Z','download_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'ways':len(data['elements']),
    'attribution':'© OpenStreetMap contributors, ODbL 1.0','license':'https://www.openstreetmap.org/copyright',
    'caveat':'Historical mapping snapshot, not proof of complete road network or passability.'},indent=2))
print('Downloaded historical highway ways:',len(data['elements']))
