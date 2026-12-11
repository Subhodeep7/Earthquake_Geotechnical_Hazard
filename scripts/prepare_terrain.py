"""Align terrain and pre-event land cover in metres, preserving invalid pixels."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import hashlib
import json
import numpy as np
import rasterio
from rasterio.merge import merge
from rasterio.warp import reproject, Resampling, transform_bounds
from rasterio.transform import from_origin
from rasterio.features import rasterize
from scipy.ndimage import sobel, minimum_filter, uniform_filter
from pyproj import Transformer
from shapely.geometry import shape, mapping
from shapely.ops import transform

def terrain_metrics(elevation, resolution):
    valid=np.isfinite(elevation)
    work=np.where(valid,elevation,0)
    dx=sobel(work,axis=1,mode='nearest')/(8*resolution)
    dy=-sobel(work,axis=0,mode='nearest')/(8*resolution)
    gradient=np.hypot(dx,dy)
    slope=np.degrees(np.arctan(gradient))
    # Downslope unit vector; flat pixels explicitly use zero components.
    east=np.divide(-dx,gradient,out=np.zeros_like(dx),where=gradient>1e-8)
    north=np.divide(-dy,gradient,out=np.zeros_like(dy),where=gradient>1e-8)
    rough=np.sqrt(np.maximum(0,uniform_filter(work*work,size=3)-uniform_filter(work,size=3)**2))
    interior=minimum_filter(valid.astype('uint8'),size=3,mode='constant',cval=0)>0
    return np.stack([np.where(valid,elevation,np.nan)]+[np.where(interior,a,np.nan) for a in (slope,east,north,rough)])

def main():
    out=Path('data/processed/terrain_palu_v1')
    out.mkdir(parents=True,exist_ok=False)
    raw=Path('data/raw/terrain')
    survey=shape(json.loads(Path('data/processed/dans_palu_v1/study_area.geojson').read_text())['features'][0]['geometry'])
    projected=transform(Transformer.from_crs(4326,32750,always_xy=True).transform,survey)
    w,s,e,n=projected.bounds
    res=30
    w=np.floor((w-300)/res)*res;s=np.floor((s-300)/res)*res
    e=np.ceil((e+300)/res)*res;n=np.ceil((n+300)/res)*res
    width,height=int((e-w)/res),int((n-s)/res)
    affine=from_origin(w,n,res,res)
    with rasterio.open(raw/'dem_119.tif') as a,rasterio.open(raw/'dem_120.tif') as b:
        src,src_transform=merge([a,b],nodata=-9999)
        elevation=np.full((height,width),np.nan,dtype='float32')
        reproject(src[0],elevation,src_transform=src_transform,src_crs=a.crs,src_nodata=-9999,
                  dst_transform=affine,dst_crs=32750,dst_nodata=np.nan,resampling=Resampling.bilinear)
    # Float64 calculations avoid cancellation in local variance at high elevations.
    metrics=terrain_metrics(elevation.astype('float64'),res).astype('float32')
    lc=np.zeros((height,width),dtype='uint8')
    with rasterio.open(raw/'landcover_2017.tif') as ds:
        reproject(ds.read(1),lc,src_transform=ds.transform,src_crs=ds.crs,src_nodata=ds.nodata,
                  dst_transform=affine,dst_crs=32750,dst_nodata=0,resampling=Resampling.nearest)
    mask=rasterize([(mapping(projected),1)],out_shape=(height,width),transform=affine,dtype='uint8')
    profile={'driver':'GTiff','height':height,'width':width,'crs':'EPSG:32750','transform':affine,'compress':'deflate'}
    names=['elevation_m','slope_deg','downslope_east','downslope_north','local_90m_elevation_std_m']
    with rasterio.open(out/'terrain.tif','w',**profile,count=5,dtype='float32',nodata=-9999) as ds:
        ds.write(np.where(np.isfinite(metrics),metrics,-9999));ds.descriptions=tuple(names)
    for filename,arr in [('landcover_2017.tif',lc),('survey_mask.tif',mask)]:
        with rasterio.open(out/filename,'w',**profile,count=1,dtype='uint8',nodata=0) as ds:ds.write(arr,1)
    inside=mask==1
    audit={'grid_shape':[height,width],'crs':'EPSG:32750','resolution_m':res,
           'terrain_bands':names,'survey_pixels':int(inside.sum()),
           'terrain_valid_fraction_in_survey':float(np.isfinite(metrics).all(axis=0)[inside].mean()),
           'landcover_valid_fraction_in_survey':float((lc[inside]!=0).mean()),
           'landcover_classes':dict(zip(*[a.tolist() for a in np.unique(lc[inside],return_counts=True)])),
           'elevation_range_m':[float(np.nanmin(elevation[inside])),float(np.nanmax(elevation[inside]))],
           'slope_range_deg':[float(np.nanmin(metrics[1][inside])),float(np.nanmax(metrics[1][inside]))],
           'limitations':['DSM includes vegetation/buildings; not bare-earth elevation.',
                          'Land cover native resolution is about 100 m; resampling adds no information.',
                          '2017 land-cover epoch is pre-event, but consolidated processing may use ancillary later information.',
                          'DEM source acquisition/fill dates vary; retrospective study, not proven real-time inputs.'],
           'source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in raw.glob('*.tif')}}
    (out/'audit.json').write_text(json.dumps(audit,indent=2))
    print(json.dumps(audit,indent=2))

if __name__=='__main__':main()
