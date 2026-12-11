"""Prepare Hokkaido rasters, mesh features, and a frozen geographic graph."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import json,hashlib
from collections import Counter
import numpy as np
import rasterio
from rasterio.merge import merge
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_origin
from rasterio.windows import from_bounds
from rasterio.features import geometry_mask
from pyproj import Transformer
from shapely.geometry import shape,mapping,box
from shapely.ops import transform
from prepare_terrain import terrain_metrics
from build_cohort import split_for_block

def main():
    configpath=Path('configs/hokkaido_v1.json');cfg=json.loads(configpath.read_text())
    out=Path('data/processed/hokkaido_v1');out.mkdir(parents=True,exist_ok=False)
    meshes=json.loads(Path('data/processed/hokkaido_labels_v1/meshes.geojson').read_text())['features']
    projector=Transformer.from_crs(4326,cfg['crs'],always_xy=True).transform
    polygons=[transform(projector,shape(f['geometry'])) for f in meshes]
    bbox=np.array([p.bounds for p in polygons]);res=cfg['terrain_resolution_m']
    w=np.floor((bbox[:,0].min()-300)/res)*res;s=np.floor((bbox[:,1].min()-300)/res)*res
    e=np.ceil((bbox[:,2].max()+300)/res)*res;n=np.ceil((bbox[:,3].max()+300)/res)*res
    width,height=int((e-w)/res),int((n-s)/res);affine=from_origin(w,n,res,res)
    raw=Path('data/raw/hokkaido_terrain')
    with rasterio.open(raw/'dem_141.tif') as a,rasterio.open(raw/'dem_142.tif') as b:
        mosaic,src_transform=merge([a,b],nodata=-9999)
        dem=np.full((height,width),np.nan,dtype='float32')
        reproject(mosaic[0],dem,src_transform=src_transform,src_crs=a.crs,src_nodata=-9999,
                  dst_transform=affine,dst_crs=cfg['crs'],dst_nodata=np.nan,resampling=Resampling.bilinear)
    terrain=terrain_metrics(dem.astype(float),res).astype('float32')
    profile={'driver':'GTiff','width':width,'height':height,'transform':affine,'crs':cfg['crs'],'compress':'deflate'}
    with rasterio.open(out/'terrain.tif','w',**profile,count=5,dtype='float32',nodata=-9999) as dst:
        dst.write(np.where(np.isfinite(terrain),terrain,-9999))
        dst.descriptions=('elevation_m','slope_deg','downslope_east','downslope_north','roughness_90m_m')
    lc=np.zeros((height,width),dtype='uint8')
    with rasterio.open(raw/'landcover_2017.tif') as ds:
        reproject(ds.read(1),lc,src_transform=ds.transform,src_crs=ds.crs,src_nodata=ds.nodata,
                  dst_transform=affine,dst_crs=cfg['crs'],dst_nodata=0,resampling=Resampling.nearest)
    with rasterio.open(out/'landcover_2017.tif','w',**profile,count=1,dtype='uint8',nodata=0) as dst:dst.write(lc,1)
    radar=[];source_info=[]
    for pathid in cfg['radar_paths']:
        path=Path(f'data/raw/hokkaido_gsi/p{pathid}.insar_unwrap.tif')
        with rasterio.open(path) as ds:
            assert 139<ds.bounds.left<143 and 41<ds.bounds.bottom<44
            native=ds.read(1).astype('float32')
            native=np.where(np.isfinite(native)&(native!=0),native/100,np.nan)
            aligned=np.full((height,width),np.nan,dtype='float32')
            reproject(native,aligned,src_transform=ds.transform,src_crs=ds.crs or 'EPSG:4326',src_nodata=np.nan,
                      dst_transform=affine,dst_crs=cfg['crs'],dst_nodata=np.nan,resampling=Resampling.nearest)
            radar.append(aligned)
            source_info.append({'path':pathid,'original_crs':str(ds.crs),'assumed_crs':'EPSG:4326' if ds.crs is None else None,
                                'resolution_degrees':list(ds.res),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    radar=np.stack(radar)
    with rasterio.open(out/'insar.tif','w',**profile,count=3,dtype='float32',nodata=-9999) as dst:
        dst.write(np.where(np.isfinite(radar),radar,-9999));dst.descriptions=tuple('source_los_'+p+'_m' for p in cfg['radar_paths'])
    lc_classes=[20,30,40,50,60,70,80,90,100,111,112,113,114,115,116,121,122,123,124,125,126,200]
    names=['elevation_mean_m','elevation_std_m','slope_mean_deg','slope_p90_deg','downslope_east_mean','downslope_north_mean','roughness_mean_m']+[f'lc_fraction_{c}' for c in lc_classes]+['lc_missing_fraction']
    terrain_count=len(names)
    for p in cfg['radar_paths']:names += [f'los_{p}_mean_m',f'los_{p}_std_m',f'los_{p}_p90_minus_p10_m',f'los_{p}_valid_fraction']
    excluded=Counter();rows=[];features=[];bs=cfg['block_size_m'];buffer=cfg['block_buffer_m']
    for i,(f,poly) in enumerate(zip(meshes,polygons)):
        props=f['properties'];c=poly.centroid;bx,by=int(c.x//bs),int(c.y//bs)
        safe=box(bx*bs+buffer,by*bs+buffer,(bx+1)*bs-buffer,(by+1)*bs-buffer)
        if not safe.covers(poly):excluded['block_buffer']+=1;continue
        if props['water_percent']>cfg['water_percent_exclude_above']:excluded['mostly_water']+=1;continue
        ww=from_bounds(*poly.bounds,transform=affine)
        r0=max(0,int(np.floor(ww.row_off)));c0=max(0,int(np.floor(ww.col_off)))
        r1=min(height,int(np.ceil(ww.row_off+ww.height)));c1=min(width,int(np.ceil(ww.col_off+ww.width)))
        local_transform=affine*rasterio.Affine.translation(c0,r0)
        inside=geometry_mask([mapping(poly)],out_shape=(r1-r0,c1-c0),transform=local_transform,invert=True)
        tt=terrain[:,r0:r1,c0:c1][:,inside];ll=lc[r0:r1,c0:c1][inside];rr=radar[:,r0:r1,c0:c1][:,inside]
        if tt.shape[1]==0 or np.isfinite(tt).all(axis=0).mean()<cfg['minimum_terrain_valid_fraction']:
            excluded['terrain_invalid']+=1;continue
        vals=[np.nanmean(tt[0]),np.nanstd(tt[0]),np.nanmean(tt[1]),np.nanpercentile(tt[1],90),np.nanmean(tt[2]),np.nanmean(tt[3]),np.nanmean(tt[4])]
        vals += [np.mean(ll==code) for code in lc_classes]+[np.mean(ll==0)]
        for a in rr:
            v=a[np.isfinite(a)]
            vals += [np.mean(v) if len(v) else np.nan,np.std(v) if len(v) else np.nan,
                     np.percentile(v,90)-np.percentile(v,10) if len(v) else np.nan,len(v)/len(a)]
        split=split_for_block(bx,by,cfg)
        # Mesh dimensions are defined in geographic coordinates, used only for graph adjacency.
        lon,lat=shape(f['geometry']).centroid.coords[0]
        gx=int(np.floor(lon*320+1e-6));gy=int(np.floor(lat*480+1e-6))
        node=len(rows)
        rec={**props,'node_id':node,'split':split,'block_x':bx,'block_y':by,'x':c.x,'y':c.y,'gx':gx,'gy':gy}
        rows.append(rec);features.append(vals)
    lookup={(r['gx'],r['gy']):i for i,r in enumerate(rows)};assert len(lookup)==len(rows)
    edges=[]
    for i,r in enumerate(rows):
        for dx,dy in ((0,1),(1,0)):
            j=lookup.get((r['gx']+dx,r['gy']+dy))
            if j is not None and rows[j]['split']==r['split']:edges.extend([(i,j),(j,i)])
    X=np.asarray(features,dtype='float32');y=np.array([r['label'] for r in rows],dtype='int64');split=np.array([r['split'] for r in rows])
    np.savez_compressed(out/'graph_raw.npz',X=X,y=y,split=split,edge_index=np.array(edges,dtype='int64').T,
                        xy=np.array([(r['x'],r['y']) for r in rows]),feature_names=np.array(names),
                        block=np.array([f"{r['block_x']}_{r['block_y']}" for r in rows]),mesh_id=np.array([r['mesh_id'] for r in rows]),
                        label_lidar=np.array([r['label_lidar'] for r in rows]))
    source_lookup={f['properties']['mesh_id']:f['geometry'] for f in meshes}
    (out/'cells.geojson').write_text(json.dumps({'type':'FeatureCollection','features':[{'type':'Feature','geometry':source_lookup[r['mesh_id']],'properties':r} for r in rows]}),encoding='utf-8')
    stats={s:{'nodes':int((split==s).sum()),'positive':int(y[split==s].sum()),'blocks':len(set(f"{r['block_x']}_{r['block_y']}" for r in rows if r['split']==s))} for s in ('train','validation','test')}
    radar_indices=[names.index(f'los_{p}_valid_fraction') for p in cfg['radar_paths']]
    any_radar=(X[:,radar_indices]>.5).any(axis=1)
    report={'nodes':len(rows),'directed_edges':len(edges),'splits':stats,'excluded':dict(excluded),
            'terrain_feature_count':terrain_count,'feature_names':names,'sources':source_info,
            'nodes_with_over_half_valid_radar_in_any_track':int(any_radar.sum()),
            'positive_nodes_with_over_half_valid_radar_in_any_track':int(any_radar[y==1].sum()),
            'radar_feature_policy':'No coherence raster supplied. Use published corrected LOS as observed, not quality-certified.',
            'passed_minimum_counts':all(v['positive']>=cfg['minimum_positive_cells_per_split'] for v in stats.values()),
            'config_sha256':hashlib.sha256(configpath.read_bytes()).hexdigest(),
            'graph_sha256':hashlib.sha256((out/'graph_raw.npz').read_bytes()).hexdigest(),
            'source_labels_sha256':hashlib.sha256(Path('data/processed/hokkaido_labels_v1/meshes.geojson').read_bytes()).hexdigest(),
            'label_attributes_used_as_predictors':False,'test_evaluated':False,
            'limitations':['LOS has cm-to-m conversion and preserved provider sign; not vertical displacement.',
                           'CRS absent from source rasters; geographic WGS84 interpretation explicitly assumed.',
                           'Exact zero values conservatively treated as missing; missingness-only control required.',
                           'No original landslide IDs in mesh labels: spatial buffer cannot certify individual-event independence.',
                           'DEM is a surface model; retrospective inputs are not a measured rapid-response deployment.']}
    (out/'audit.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k not in ('feature_names','sources')},indent=2))

if __name__=='__main__':main()
