"""Freeze a label-independent geographic split and raw feature graph."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import hashlib
import json
from collections import Counter
import numpy as np
import rasterio
from pyproj import Transformer
from shapely.geometry import shape, box, mapping
from shapely.ops import transform
from shapely.strtree import STRtree

def split_for_block(bx,by,config):
    digest=hashlib.sha256(f"{config['split_seed']}:{bx}:{by}".encode()).hexdigest()
    bucket=int(digest[:8],16)%10
    return next(k for k,v in config['split_hash_buckets'].items() if bucket in v)

def main():
    config_path=Path('configs/cohort_v1.json');config=json.loads(config_path.read_text())
    out=Path('data/processed/cohort_palu_v1');out.mkdir(parents=True,exist_ok=False)
    projection=Transformer.from_crs(4326,32750,always_xy=True).transform
    inverse=Transformer.from_crs(32750,4326,always_xy=True).transform
    root=Path('data/processed')
    survey=transform(projection,shape(json.loads((root/'dans_palu_v1/study_area.geojson').read_text())['features'][0]['geometry']))
    inner=survey.buffer(-config['survey_border_buffer_m'])
    polygons=[transform(projection,shape(f['geometry'])) for f in json.loads((root/'dans_palu_v1/Coseismic_C.geojson').read_text())['features']]
    tree=STRtree(polygons)
    with rasterio.open(root/'terrain_palu_v1/terrain.tif') as ds:
        terrain=ds.read(masked=True).filled(np.nan);affine=ds.transform
    with rasterio.open(root/'terrain_palu_v1/landcover_2017.tif') as ds:lc=ds.read(1)
    with rasterio.open(root/'licsar_palu_v1/radar.tif') as ds:radar=ds.read(masked=True).filled(np.nan)
    classes=[20,30,40,50,60,70,80,90,100,111,112,113,114,115,116,121,122,123,124,125,126,200]
    names=['elevation_mean_m','elevation_std_m','slope_mean_deg','slope_p90_deg',
           'downslope_east_mean','downslope_north_mean','roughness_mean_m']+[f'lc_fraction_{c}' for c in classes]+['lc_missing_fraction','coherence_mean','coherence_std','coherence_valid_fraction']
    rows=[];excluded=Counter();cs=config['cell_size_m'];bs=config['block_size_m'];buf=config['block_border_buffer_m']
    minx,miny,maxx,maxy=survey.bounds
    for iy in range(int(np.floor(miny/cs)),int(np.ceil(maxy/cs))):
        for ix in range(int(np.floor(minx/cs)),int(np.ceil(maxx/cs))):
            x,y=ix*cs,iy*cs;cell=box(x,y,x+cs,y+cs)
            if not inner.covers(cell):excluded['outside_inner_survey']+=1;continue
            bx,by=int(x//bs),int(y//bs)
            if x-bx*bs<buf or y-by*bs<buf or (bx+1)*bs-(x+cs)<buf or (by+1)*bs-(y+cs)<buf:
                excluded['spatial_block_buffer']+=1;continue
            col=int(round((x-affine.c)/30));row=int(round((affine.f-(y+cs))/30));k=cs//30
            tt=terrain[:,row:row+k,col:col+k];ll=lc[row:row+k,col:col+k];rr=radar[:,row:row+k,col:col+k]
            if tt.shape!=(5,k,k) or not np.isfinite(tt).all():excluded['terrain_invalid']+=1;continue
            if np.mean(np.isin(ll,[80,200]))>config['water_fraction_exclusion_above']:excluded['mostly_water']+=1;continue
            values=[np.mean(tt[0]),np.std(tt[0]),np.mean(tt[1]),np.percentile(tt[1],90),np.mean(tt[2]),np.mean(tt[3]),np.mean(tt[4])]
            values += [np.mean(ll==c) for c in classes]+[np.mean(ll==0)]
            valid=np.isfinite(rr[0]);values += [np.mean(rr[0][valid]) if valid.any() else np.nan,np.std(rr[0][valid]) if valid.any() else np.nan,np.mean(valid)]
            intersections=[(int(i),polygons[i].intersection(cell).area) for i in tree.query(cell)]
            positives=[i for i,a in intersections if a>0]
            rows.append({'ix':ix,'iy':iy,'block_x':bx,'block_y':by,'split':split_for_block(bx,by,config),
                         'x':x+cs/2,'y':y+cs/2,'features':values,'label':int(bool(positives)),
                         'landslide_source_rows':positives,'cell':cell,
                         'los_valid_fraction':float(np.isfinite(rr[1]).mean())})
    # If a polygon spans splits despite buffers, quarantine every affected cell.
    membership={}
    for r in rows:
        for p in r['landslide_source_rows']:membership.setdefault(p,set()).add(r['split'])
    conflicts={p for p,splits in membership.items() if len(splits)>1}
    kept=[]
    for r in rows:
        if conflicts.intersection(r['landslide_source_rows']):excluded['polygon_cross_split']+=1
        else:kept.append(r)
    rows=kept
    index={(r['ix'],r['iy']):i for i,r in enumerate(rows)}
    edges=[]
    for i,r in enumerate(rows):
        for dx,dy in ((0,1),(1,0)):
            j=index.get((r['ix']+dx,r['iy']+dy))
            if j is not None and rows[j]['split']==r['split']:edges.extend([(i,j),(j,i)])
    X=np.array([r['features'] for r in rows],dtype='float32');Y=np.array([r['label'] for r in rows],dtype='int64')
    split=np.array([r['split'] for r in rows]);edge_index=np.array(edges,dtype='int64').T
    np.savez_compressed(out/'graph_raw.npz',X=X,y=Y,split=split,edge_index=edge_index,
                        feature_names=np.array(names),xy=np.array([(r['x'],r['y']) for r in rows]),
                        los_valid_fraction=np.array([r['los_valid_fraction'] for r in rows]))
    features=[]
    for i,r in enumerate(rows):
        props={k:v for k,v in r.items() if k not in ('features','cell')};props['node_id']=i
        features.append({'type':'Feature','geometry':mapping(transform(inverse,r['cell'])),'properties':props})
    (out/'cells.geojson').write_text(json.dumps({'type':'FeatureCollection','features':features}),encoding='utf-8')
    stats={s:{'nodes':int((split==s).sum()),'positive_cells':int(Y[split==s].sum()),
              'blocks':len({(r['block_x'],r['block_y']) for r in rows if r['split']==s})} for s in ('train','validation','test')}
    passed=all(s['positive_cells']>=config['minimum_positive_cells_per_split'] for s in stats.values())
    report={'nodes':len(rows),'directed_edges':len(edges),'features':names,'splits':stats,'excluded':dict(excluded),
            'conflicting_polygon_ids':sorted(conflicts),'split_minimum_count_passed':passed,
            'geographic_split_frozen':True,'training_performed':False,
            'eligible_experiment':'Retrospective terrain versus terrain-plus-coherence, subject to review',
            'full_deformation_experiment_ready':False,
            'quality_los_nodes_with_any_data':sum(r['los_valid_fraction']>0 for r in rows),
            'positive_cells_with_any_quality_los':sum(r['label'] and r['los_valid_fraction']>0 for r in rows),
            'config_sha256':hashlib.sha256(config_path.read_bytes()).hexdigest(),
            'graph_sha256':hashlib.sha256((out/'graph_raw.npz').read_bytes()).hexdigest(),
            'limitations':['No imputation/scaling fitted. Fit on training only.',
                           '300 m cells are mapping units, not independent landslides.',
                           'Labels describe mapped failures, not complete physical ground truth.',
                           'Coherence and its availability are predictors; quality-controlled LOS excluded from X.',
                           'One event, sparse blocks, and spatial correlation limit generalization claims.']}
    (out/'audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))

if __name__=='__main__':main()
