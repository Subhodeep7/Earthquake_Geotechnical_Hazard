"""Inspect candidate external-event radar metadata without evaluating labels/models."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import requests,rasterio
from bs4 import BeautifulSoup
from urllib.parse import urljoin
url='https://research-opendata.gsi.go.jp/tech_data/2025-006-S/download-e.html';p=Path('data/catalogs/kumamoto_candidate');p.mkdir(parents=True,exist_ok=True)
page=p/'download.html'
if not page.exists():
    r=requests.get(url,timeout=40);r.raise_for_status();page.write_bytes(r.content)
soup=BeautifulSoup(page.read_bytes(),'html.parser');records=[]
for name in ('p028.insar_unwrap.tif','p126.insar_unwrap.tif'):
    link=next(a['href'] for a in soup.find_all('a',href=True) if a['href'].endswith('/'+name) or a['href']==name);source=urljoin(url,link)
    print('Inspecting',source,flush=True)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif',GDAL_HTTP_TIMEOUT='30',GDAL_HTTP_MAX_RETRY='0'):
        with rasterio.open(source) as ds:
            records.append({'url':source,'crs':str(ds.crs),'bounds':list(ds.bounds),'width':ds.width,'height':ds.height,'nodata':str(ds.nodata),'tags':ds.tags(),'resolution':list(ds.res)})
report={'source_page':url,'units':'cm per provider page','observed_InSAR_products':records,
    'uncertainty_available':'Provider lists p028.insar_unwrap.std.tif and p126.insar_unwrap.std.tif',
    'paper':'https://doi.org/10.1093/gji/ggae435',
    'status':'Metadata reconnaissance only; no inventory downloaded, no model inference, no external performance result',
    'protocol_gate_CRS_documented_in_TIFF':all(r['crs']!='None' for r in records),
    'still_required':['Acquisition dates and missing-data semantics','Independent label provenance and overlap','Pre-event land cover and terrain temporal audit','Cross-event development lock before test']}
Path('reports/kumamoto_feasibility_probe.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
