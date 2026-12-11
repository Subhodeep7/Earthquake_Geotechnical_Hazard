"""Append separately versioned shaking context; never alter frozen model features."""
import sys,json,hashlib,base64,io,xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import requests,numpy as np
from scipy.interpolate import RegularGridInterpolator

raw=Path('data/raw/hokkaido_shaking');meta=json.loads((raw/'available_products.json').read_text())
# Prefer the within-event-year USGS release to the later Atlas reprocessing.
product=next(p for p in meta['products'] if p['source']=='us');item=product['contents']['download/grid.xml'];path=raw/'us_20181106_grid.xml'
assert item['length']<20_000_000
if not path.exists():
    with requests.get(item['url'],stream=True,timeout=60) as r:
        r.raise_for_status();chunks=[];n=0
        for chunk in r.iter_content(1024*1024):
            n+=len(chunk)
            if n>20_000_000:raise ValueError('Download cap')
            chunks.append(chunk)
    data=b''.join(chunks);assert len(data)==item['length'];path.write_bytes(data)
digest=hashlib.sha256(path.read_bytes()).digest();assert base64.b64encode(digest).decode()==item['sha256']
root=ET.fromstring(path.read_bytes());fields={};spec=None;text=None
for el in root:
    name=el.tag.split('}')[-1]
    if name=='grid_field':fields[el.attrib['name']]=el.attrib
    if name=='grid_specification':spec=el.attrib
    if name=='grid_data':text=el.text
assert spec and text
a=np.loadtxt(io.StringIO(text));nlon=int(spec['nlon']);nlat=int(spec['nlat']);assert a.shape[0]==nlon*nlat
col=lambda name:int(fields[name]['index'])-1
lon=np.unique(a[:,col('LON')]);lat=np.unique(a[:,col('LAT')]);assert len(lon)==nlon and len(lat)==nlat
cells=json.loads(Path('data/processed/hokkaido_v1/cells.geojson').read_text())['features']
from shapely.geometry import shape
coords=np.array([(shape(f['geometry']).centroid.y,shape(f['geometry']).centroid.x) for f in cells])
chosen=[k for k in ('MMI','PGA','PGV','PSA03','PSA10','PSA30') if k in fields];values=[]
rows=np.searchsorted(lat,a[:,col('LAT')]);cols=np.searchsorted(lon,a[:,col('LON')])
for name in chosen:
    grid=np.full((nlat,nlon),np.nan);grid[rows,cols]=a[:,col(name)];assert np.isfinite(grid).all()
    values.append(RegularGridInterpolator((lat,lon),grid,bounds_error=True)(coords))
out=Path('data/processed/hokkaido_shaking_context_v1');out.mkdir(parents=True,exist_ok=True)
np.savez_compressed(out/'context.npz',mesh_id=np.array([f['properties']['mesh_id'] for f in cells]),
    X=np.array(values).T,feature_names=np.array(chosen),units=np.array([fields[k]['units'] for k in chosen]))
report={'source_url':item['url'],'source':'USGS ShakeMap','product_source':product['source'],
    'process_timestamp':product['properties']['process-timestamp'],'event_time':product['properties']['eventtime'],
    'source_sha256':digest.hex(),'grid_specification':spec,'fields':{k:fields[k] for k in chosen},'cells':len(cells),
    'sampling':'Bilinear interpolation at cell centroids; original ShakeMap support retained in metadata',
    'primary_experiment_changed':False,'model_trained':False,
    'limitations':['November 2018 revised product, not the initial emergency-release map.','Shaking values are modeled estimates; no finer information is created by interpolation.','Context is not incorporated into original model selection or test scores.']}
(out/'provenance.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
