"""Reaggregate alternative LOS interpretation only for development partitions."""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import numpy as np,rasterio
from rasterio.warp import reproject,Resampling
from rasterio.windows import from_bounds
from rasterio.features import geometry_mask
from shapely.geometry import shape,mapping
from shapely.ops import transform
from pyproj import Transformer

out=Path('data/processed/zero_sensitivity_v1');out.mkdir(parents=True,exist_ok=True)
g=np.load('data/processed/hokkaido_v1/graph_raw.npz');ids=np.flatnonzero(g['split']!='test');X=g['X'][ids].copy()
cells=json.loads(Path('data/processed/hokkaido_v1/cells.geojson').read_text())['features'];names=list(g['feature_names'])
with rasterio.open('data/processed/hokkaido_v1/insar.tif') as ds:height,width=ds.height,ds.width;affine=ds.transform;crs=ds.crs
radar=[]
for track in ('018','116','122'):
    with rasterio.open(f'data/raw/hokkaido_gsi/p{track}.insar_unwrap.tif') as ds:
        a=ds.read(1).astype('float32')/100;a[~np.isfinite(a)]=np.nan
        aligned=np.full((height,width),np.nan,dtype='float32')
        reproject(a,aligned,src_transform=ds.transform,src_crs=ds.crs or 'EPSG:4326',src_nodata=np.nan,
            dst_transform=affine,dst_crs=crs,dst_nodata=np.nan,resampling=Resampling.nearest)
        radar.append(aligned)
radar=np.array(radar);project=Transformer.from_crs(4326,crs,always_xy=True).transform
for row,i in enumerate(ids):
    poly=transform(project,shape(cells[i]['geometry']));window=from_bounds(*poly.bounds,transform=affine)
    r0=max(0,int(np.floor(window.row_off)));c0=max(0,int(np.floor(window.col_off)))
    r1=min(height,int(np.ceil(window.row_off+window.height)));c1=min(width,int(np.ceil(window.col_off+window.width)))
    mask=geometry_mask([mapping(poly)],out_shape=(r1-r0,c1-c0),transform=affine*rasterio.Affine.translation(c0,r0),invert=True)
    for j,track in enumerate(('018','116','122')):
        a=radar[j,r0:r1,c0:c1][mask];v=a[np.isfinite(a)];start=names.index('los_'+track+'_mean_m')
        X[row,start:start+4]=[np.mean(v) if len(v) else np.nan,np.std(v) if len(v) else np.nan,
            np.percentile(v,90)-np.percentile(v,10) if len(v) else np.nan,len(v)/len(a)]
assert np.array_equal(X[:,:30],g['X'][ids,:30])
np.savez_compressed(out/'development_features.npz',X=X,y=g['y'][ids],split=g['split'][ids],node_ids=ids,feature_names=g['feature_names'])
fractions=[names.index('los_'+track+'_valid_fraction') for track in ('018','116','122')]
delta=X[:,fractions]-g['X'][ids][:,fractions];assert (delta>=-1e-6).all()
audit={'development_cells':len(ids),'test_cells_reaggregated':0,'terrain_unchanged':True,
    'cells_with_any_availability_change':int((delta>1e-6).any(axis=1).sum()),'mean_valid_fraction_increase_per_track':delta.mean(axis=0).tolist(),
    'config_sha256':hashlib.sha256(Path('configs/zero_sensitivity_v1.json').read_bytes()).hexdigest(),
    'source_cohort_sha256':hashlib.sha256(Path('data/processed/hokkaido_v1/graph_raw.npz').read_bytes()).hexdigest(),
    'interpretation':'Finite zeros retained; this alternative is not claimed to be correct.'}
(out/'audit.json').write_text(json.dumps(audit,indent=2));print(json.dumps(audit,indent=2))
