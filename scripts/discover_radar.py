"""Find event-spanning LiCSAR products from public directory listings."""
import json
import re
from pathlib import Path
from datetime import datetime
import requests

out=Path('data/catalogs')
frames=json.loads((out/'licsar_palu_frames.json').read_text())
results=[]
for frame in frames:
    base=f'https://gws-access.jasmin.ac.uk/public/nceo_geohazards/LiCSAR_products/{int(frame[:3])}/{frame}/'
    for candidate_base in (base,base.replace('LiCSAR_products/','LiCSAR_products.future/')):
        try:
            url=candidate_base+'interferograms/'
            r=requests.get(url,timeout=30)
            (out/f'{frame}_{"future" if "future" in url else "current"}.html').write_text(r.text,encoding='utf-8')
            pairs=sorted(set(re.findall(r'(20\d{6}_20\d{6})',r.text)))
            spanning=[p for p in pairs if p[:8]<'20180928'<p[9:] and p[:4]=='2018' and p[9:13]=='2018']
            spanning.sort(key=lambda p:(datetime.strptime(p[9:],'%Y%m%d')-datetime.strptime(p[:8],'%Y%m%d')).days)
            rec={'frame':frame,'url':url,'status':r.status_code,'pairs_total':len(pairs),'event_pairs':spanning}
            results.append(rec);print(json.dumps(rec),flush=True)
        except requests.RequestException as exc:
            results.append({'frame':frame,'url':url,'error':str(exc)})
(out/'licsar_event_pairs.json').write_text(json.dumps(results,indent=2))
