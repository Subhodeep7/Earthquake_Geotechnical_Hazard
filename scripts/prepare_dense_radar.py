"""Quality masks and co-registered radar layers; no spatial filling of phase."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import json
import numpy as np
import rasterio
from rasterio.warp import reproject, Resampling
from rasterio.features import rasterize
from shapely.geometry import shape
from pyproj import Transformer
from shapely.ops import transform

out=Path('data/processed/licsar_palu_v1');out.mkdir(parents=True,exist_ok=False)
with rasterio.open('data/processed/terrain_palu_v1/terrain.tif') as target:
    profile=target.profile.copy();height,width=target.shape;affine=target.transform
with rasterio.open('data/processed/terrain_palu_v1/survey_mask.tif') as d:survey=d.read(1)>0
landslides=json.loads(Path('data/processed/dans_palu_v1/Coseismic_C.geojson').read_text())['features']
project=Transformer.from_crs(4326,32750,always_xy=True).transform
failure=rasterize([(transform(project,shape(f['geometry'])),1) for f in landslides],
                  out_shape=(height,width),transform=affine,all_touched=True,dtype='uint8')>0
arrays=[]
raw=Path('data/raw/licsar_palu')
with rasterio.open(raw/'20180607_20181005.geo.unw.tif') as phase, rasterio.open(raw/'20180607_20181005.geo.cc.tif') as quality:
    if phase.shape!=quality.shape or not phase.transform.almost_equals(quality.transform):
        raise ValueError('Source phase/coherence grids differ')
    phi=phase.read(1);cc=quality.read(1).astype('float32')/255.0
    # Provider documents zero phase as masked. Preserve NaNs, too.
    valid=np.isfinite(phi)&(phi!=0)&(cc>=0.3)
    # Nominal Sentinel-1 carrier 5.405 GHz. Positive phase = increasing range.
    los=np.where(valid,phi*(299792458/5.405e9)/(4*np.pi),np.nan).astype('float32')
    # Coherence zero is indistinguishable from provider nodata; retain as missing.
    cc=np.where(cc>0,cc,np.nan)
    for src in (cc,los):
        dst=np.full((height,width),np.nan,dtype='float32')
        reproject(src,dst,src_transform=phase.transform,src_crs=phase.crs,src_nodata=np.nan,
                  dst_transform=affine,dst_crs=profile['crs'],dst_nodata=np.nan,
                  resampling=Resampling.nearest)
        arrays.append(dst)
    raw_phase=np.where(np.isfinite(phi)&(phi!=0),phi,np.nan)
    dst=np.full((height,width),np.nan,dtype='float32')
    reproject(raw_phase,dst,src_transform=phase.transform,src_crs=phase.crs,src_nodata=np.nan,
              dst_transform=affine,dst_crs=profile['crs'],dst_nodata=np.nan,resampling=Resampling.nearest)
    arrays.append(dst)
    source_resolution=list(phase.res)
names=['coherence_0_to_1','los_range_increase_m_cc_ge_0p3','unwrapped_phase_rad_unfiltered']
profile.update(count=3,dtype='float32',nodata=-9999)
with rasterio.open(out/'radar.tif','w',**profile) as dest:
    dest.write(np.where(np.isfinite(arrays),arrays,-9999));dest.descriptions=tuple(names)
audit={'pair':'20180607_20181005','interval_days':120,'native_resolution_degrees':source_resolution,
       'aligned_resolution_m':30,'coherence_threshold':0.3,'phase_zero_masked':True,
       'coherence_coverage_in_survey':float(np.isfinite(arrays[0])[survey].mean()),
       'unwrapped_phase_coverage_in_survey':float(np.isfinite(arrays[2])[survey].mean()),
       'quality_masked_los_coverage_in_survey':float(np.isfinite(arrays[1])[survey].mean()),
       'quality_masked_los_coverage_on_failure_pixels':float(np.isfinite(arrays[1])[survey&failure].mean()),
       'coherence_quantiles_in_survey':np.nanquantile(arrays[0][survey],[0,.25,.5,.75,1]).tolist(),
       'full_insar_model_ready':False,
       'limitations':['120-day pair contains pre/post-event changes, atmosphere and possible unwrapping errors.',
                      'Near-total phase loss; do not interpolate or treat missing phase as zero displacement.',
                      'LOS sign is positive away from satellite; arbitrary provider reference, no stable-ground referencing verified.',
                      'Nearest-neighbor alignment preserves holes but does not increase native radar resolution.',
                      'Coherence relates to many surface changes and is not a unique landslide indicator.']}
(out/'audit.json').write_text(json.dumps(audit,indent=2));print(json.dumps(audit,indent=2))
