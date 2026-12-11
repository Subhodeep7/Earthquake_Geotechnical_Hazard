"""Clip official global rasters to the published Hokkaido survey extent."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import json,hashlib
import rasterio
from rasterio.windows import from_bounds,Window

out=Path('data/raw/hokkaido_terrain');out.mkdir(parents=True,exist_ok=True)
b=json.loads(Path('data/processed/hokkaido_labels_v1/audit.json').read_text())['bounds']
b=(b[0]-.01,b[1]-.01,b[2]+.01,b[3]+.01)
sources=[]
for lon in (141,142):
    tile=f'Copernicus_DSM_COG_10_N42_00_E{lon:03d}_00_DEM'
    sources.append((f'dem_{lon}.tif',f'https://copernicus-dem-30m.s3.eu-central-1.amazonaws.com/{tile}/{tile}.tif'))
catalog=Path('data/catalogs/landcover2017.json')
if not catalog.exists():
    import requests
    response=requests.get('https://zenodo.org/api/records/3518036',timeout=45);response.raise_for_status()
    metadata=response.json();assert 'files' in metadata
    catalog.parent.mkdir(parents=True,exist_ok=True);catalog.write_text(json.dumps(metadata,indent=2))
lc=json.loads(catalog.read_text())
sources.append(('landcover_2017.tif',next(f['links']['self'] for f in lc['files'] if 'Discrete-Classification-map' in f['key'])))
records=[]
with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif,content',GDAL_HTTP_TIMEOUT='40',GDAL_HTTP_MAX_RETRY='1'):
    for name,url in sources:
        path=out/name;metadata=out/(name+'.json')
        if path.exists() and metadata.exists():records.append(json.loads(metadata.read_text()));continue
        print('Reading',name,flush=True)
        with rasterio.open(url) as ds:
            assert ds.crs.to_epsg()==4326
            bb=(max(b[0],ds.bounds.left),max(b[1],ds.bounds.bottom),min(b[2],ds.bounds.right),min(b[3],ds.bounds.top))
            window=from_bounds(*bb,ds.transform).round_offsets().round_lengths().intersection(Window(0,0,ds.width,ds.height))
            assert window.width*window.height<5_000_000
            a=ds.read(1,window=window)
            with rasterio.open(path,'w',driver='GTiff',count=1,dtype=str(a.dtype),height=a.shape[0],width=a.shape[1],
                               transform=ds.window_transform(window),crs=ds.crs,nodata=ds.nodata,compress='deflate') as dst:dst.write(a,1)
            rec={'url':url,'name':name,'bounds':bb,'source_resolution_degrees':ds.res,'bytes':path.stat().st_size,
                 'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
            metadata.write_text(json.dumps(rec,indent=2));records.append(rec);print(json.dumps(rec),flush=True)
(out/'provenance.json').write_text(json.dumps(records,indent=2))
