"""Follow actual CEDA links; keep exact phase and coherence source bytes."""
import hashlib
import json
from pathlib import Path
from bs4 import BeautifulSoup
import requests

out=Path('data/raw/licsar_palu');out.mkdir(parents=True,exist_ok=True)
soup=BeautifulSoup(Path('data/catalogs/licsar_pair_noslash.html').read_text(),'html.parser')
records=[]
for suffix in ('.geo.unw.tif','.geo.cc.tif'):
    link=next(a for a in soup.find_all('a') if a.text.endswith(suffix))
    path=out/link.text
    if path.exists():
        payload=path.read_bytes();url=link['href']
    else:
        r=requests.get(link['href'],timeout=45);r.raise_for_status()
        if 'tiff' not in r.headers.get('Content-Type',''):raise ValueError('Expected TIFF')
        payload=r.content;url=r.url
        if len(payload)>100_000_000:raise ValueError('Unexpected size')
        path.write_bytes(payload)
    records.append({'name':path.name,'url':url,'bytes':len(payload),
                    'sha256':hashlib.sha256(payload).hexdigest()})
(out/'provenance.json').write_text(json.dumps({'frame':'134D_09191_141311',
    'start':'2018-06-07','end':'2018-10-05','interval_days':120,'files':records,
    'acknowledgement':'LiCSAR contains modified Copernicus Sentinel data 2018 analysed by COMET. LiCSAR uses JASMIN.',
    'citation':'https://doi.org/10.3390/rs12152430'},indent=2))
print(json.dumps(records,indent=2))
