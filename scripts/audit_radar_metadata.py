"""Document source metadata without changing frozen raster interpretations."""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import numpy as np,rasterio
records=[]
for track in ('018','116','122'):
    p=Path(f'data/raw/hokkaido_gsi/p{track}.insar_unwrap.tif')
    with rasterio.open(p) as ds:
        a=ds.read(1);finite=np.isfinite(a);zero=finite&(a==0)
        records.append({'track':track,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'crs':str(ds.crs),
            'bounds':list(ds.bounds),'transform':list(ds.transform),'nodata':str(ds.nodata),
            'tags':ds.tags(),'band_tags':ds.tags(1),'pixels':a.size,'finite_pixels':int(finite.sum()),
            'exact_zero_pixels':int(zero.sum()),'nonfinite_pixels':int((~finite).sum()),
            'nonzero_range_source_cm':[float(a[finite&~zero].min()),float(a[finite&~zero].max())]})
report={'records':records,'documented_units':'cm, official GSI download page',
    'source_page':'https://research-opendata.gsi.go.jp/tech_data/2025-008-C/download.html',
    'publication_page':'https://research-opendata.gsi.go.jp/tech_data/2025-008-C/2025-008-C-lp.html',
    'confirmed':['Provider identifies products as observed ALOS-2 LOS displacement.','Source raster CRS is absent.','Exact zeros and nonfinite pixels are counted separately.'],
    'unresolved':['WGS84 is a processing assumption, not explicit CRS metadata.','Exact-zero-to-missing semantics are not confirmed by the consulted provider pages.','No pixel coherence/uncertainty raster provided.'],
    'decision':'Preserve original benchmark and disclose assumptions. Numerical patterns do not prove missing-data semantics. Provider inquiry requires user authorization before sending.'}
Path('reports/radar_metadata_audit.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='records'},indent=2))
