"""Read bounded raster windows over HTTPS; never download global rasters."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import hashlib
import json
import rasterio
from rasterio.windows import from_bounds, Window
from shapely.geometry import shape

out=Path('data/raw/terrain');out.mkdir(parents=True,exist_ok=True)
survey=shape(json.loads(Path('data/processed/dans_palu_v1/study_area.geojson').read_text())['features'][0]['geometry'])
w,s,e,n=survey.bounds
bounds=(w-.015,s-.015,e+.015,n+.015)
sources=[]
for lon in (119,120):
    tile=f'Copernicus_DSM_COG_10_S02_00_E{lon:03d}_00_DEM'
    sources.append((f'dem_{lon}.tif',f'https://copernicus-dem-30m.s3.eu-central-1.amazonaws.com/{tile}/{tile}.tif','Copernicus GLO-30 DSM, AWS 2021 release'))
lc=json.loads(Path('data/catalogs/landcover2017.json').read_text())
f=next(f for f in lc['files'] if 'Discrete-Classification-map' in f['key'])
sources.append(('landcover_2017.tif',f['links']['self'],'CGLS LC100 2017 v3.0.1'))
records=[]
with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif,content',
                  GDAL_HTTP_TIMEOUT='40',GDAL_HTTP_MAX_RETRY='1',VSI_CACHE=True):
    for name,url,source in sources:
        path=out/name
        sidecar=out/(name+'.json')
        if path.exists() and sidecar.exists():
            rec=json.loads(sidecar.read_text());records.append(rec);print(name,'cached',flush=True);continue
        print('Opening',name,flush=True)
        try:
            with rasterio.open(url) as ds:
                assert ds.crs.to_epsg()==4326
                clip=(max(bounds[0],ds.bounds.left),max(bounds[1],ds.bounds.bottom),
                      min(bounds[2],ds.bounds.right),min(bounds[3],ds.bounds.top))
                window=from_bounds(*clip,transform=ds.transform).round_offsets().round_lengths()
                window=window.intersection(Window(0,0,ds.width,ds.height))
                assert window.width*window.height<6_000_000,'Window too large'
                arr=ds.read(1,window=window)
                profile={'driver':'GTiff','width':arr.shape[1],'height':arr.shape[0],
                         'count':1,'dtype':str(arr.dtype),'crs':ds.crs,
                         'transform':ds.window_transform(window),'nodata':ds.nodata,
                         'compress':'deflate'}
                with rasterio.open(path,'w',**profile) as dest:dest.write(arr,1)
                rec={'name':name,'url':url,'source':source,'source_shape':[ds.height,ds.width],
                     'native_resolution':list(ds.res),'source_nodata':ds.nodata,
                     'clip_shape':list(arr.shape),'bounds_requested':bounds,
                     'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size}
                sidecar.write_text(json.dumps(rec,indent=2));records.append(rec)
                print(name,arr.shape,rec['bytes'],'bytes',flush=True)
        except Exception as exc:
            rec={'name':name,'url':url,'error':str(exc)};records.append(rec);print(rec,flush=True)
(out/'acquisition.json').write_text(json.dumps(records,indent=2))
