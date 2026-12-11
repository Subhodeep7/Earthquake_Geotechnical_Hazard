"""Export frozen-model GIS scores and observed road/cell intersections."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import numpy as np
import torch,joblib,rasterio
from rasterio.features import rasterize
from shapely.geometry import shape,mapping,LineString
from shapely.ops import transform
from shapely.strtree import STRtree
from pyproj import Transformer
from research_models import TrainTransform,SmallNet,local_edges,normalized_adjacency

out=Path('outputs/hokkaido_experiment_v1');dest=Path('outputs/gis');dest.mkdir(parents=True,exist_ok=True)
cfg=json.loads(Path('configs/experiment_hokkaido_v1.json').read_text());lock=json.loads((out/'selection_lock.json').read_text())
g=np.load('data/processed/hokkaido_v1/graph_raw.npz');cells=json.loads(Path('data/processed/hokkaido_v1/cells.geojson').read_text())['features']
torch.set_num_threads(2)
scores={}
for key in dict.fromkeys([lock['selected'],'gcn__terrain_insar']):
    allscore=np.empty(len(cells))
    for split in ('train','validation','test'):
        ids=np.flatnonzero(g['split']==split);adj=normalized_adjacency(local_edges(g['edge_index'],ids,len(cells)),len(ids));ps=[]
        for runkey in lock['comparisons'][key]['runs']:
            r=json.loads((out/(runkey+'.json')).read_text());x=TrainTransform.from_state(r['preprocessor']).transform(g['X'][ids][:,r['columns']])
            if r['model'] in ('logistic','random_forest'):p=joblib.load(r['model_file']).predict_proba(x)[:,1]
            else:
                nc=cfg['neural'];model=SmallNet(x.shape[1],nc['hidden'],nc['dropout'],r['model']=='gcn')
                model.load_state_dict(torch.load(r['model_file'],weights_only=True,map_location='cpu'));model.eval()
                with torch.no_grad():p=torch.sigmoid(model(torch.from_numpy(x),adj)).numpy()
            ps.append(p)
        allscore[ids]=np.mean(ps,axis=0)
    scores[key]=allscore
test=np.load(out/'test_predictions.npz');assert np.allclose(scores[lock['selected']][test['node_ids']],test[lock['selected']],atol=1e-7)
threshold=lock['comparisons'][lock['selected']]['threshold']
roles={'train':'in_sample_diagnostic','validation':'used_for_selection','test':'held_out_evaluation'}
for i,f in enumerate(cells):
    f['properties'].update(selected_score=float(scores[lock['selected']][i]),gcn_insar_score=float(scores['gcn__terrain_insar'][i]),
        inspection_candidate=bool(scores[lock['selected']][i]>=threshold),prediction_role=roles[g['split'][i]],model=lock['selected'])
(dest/'cell_scores.geojson').write_text(json.dumps({'type':'FeatureCollection','features':cells}),encoding='utf-8')
(dest/'heldout_scores.geojson').write_text(json.dumps({'type':'FeatureCollection','features':[f for f in cells if f['properties']['split']=='test']}),encoding='utf-8')
project=Transformer.from_crs(4326,32654,always_xy=True).transform
polys=[transform(project,shape(f['geometry'])) for f in cells]
with rasterio.open('data/processed/hokkaido_v1/terrain.tif') as ds:
    profile=ds.profile;profile.update(count=1,dtype='float32',nodata=-9999)
    raster=rasterize([(polys[i],float(scores[lock['selected']][i])) for i in test['node_ids']],out_shape=(ds.height,ds.width),transform=ds.transform,fill=-9999,dtype='float32')
with rasterio.open(dest/'heldout_scores.tif','w',**profile) as ds:
    ds.write(raster,1);ds.update_tags(support='approximately 250 m meshes; 30 m rasterization adds no spatial information',score='uncalibrated',model=lock['selected'])
roadfile=Path('data/raw/hokkaido_osm/roads_20180905.json');segments=[];roads=0
if roadfile.exists():
    raw=json.loads(roadfile.read_text());tree=STRtree(polys)
    for way in raw['elements']:
        coords=[(v['lon'],v['lat']) for v in way.get('geometry',[]) if v and 'lon' in v]
        if len(coords)<2:continue
        road=transform(project,LineString(coords));roads+=1
        for i in tree.query(road,predicate='intersects'):
            geom=road.intersection(polys[i])
            if geom.length<1:continue
            reverse=Transformer.from_crs(32654,4326,always_xy=True).transform
            segments.append({'type':'Feature','geometry':mapping(transform(reverse,geom)),
                'properties':{'osm_way_id':way['id'],'highway':way.get('tags',{}).get('highway'),
                'mesh_id':str(g['mesh_id'][i]),'split':str(g['split'][i]),'prediction_role':roles[g['split'][i]],
                'length_m':geom.length,'selected_score':float(scores[lock['selected']][i]),
                'inspection_candidate':bool(scores[lock['selected']][i]>=threshold),'snapshot':'2018-09-05T18:00:00Z'}})
    (dest/'road_exposure.geojson').write_text(json.dumps({'type':'FeatureCollection','features':segments}),encoding='utf-8')
audit={'selected_model':lock['selected'],'validation_threshold':threshold,'cells':len(cells),'test_cells':len(test['y']),
    'road_data_status':'available' if roadfile.exists() else 'unavailable: public endpoints failed; no road exposure result',
    'road_ways_downloaded':roads if roadfile.exists() else None,'road_cell_intersections':len(segments) if roadfile.exists() else None,
    'heldout_road_length_km':sum(f['properties']['length_m'] for f in segments if f['properties']['split']=='test')/1000 if roadfile.exists() else None,
    'heldout_candidate_road_length_km':sum(f['properties']['length_m'] for f in segments if f['properties']['split']=='test' and f['properties']['inspection_candidate'])/1000 if roadfile.exists() else None,
    'warnings':['Road length is mapped way geometry, potentially separate carriageways; not unique physical route length.',
        'Scores rank mapped ground-failure association, not structural damage, subsidence magnitude or route passability.',
        'White/nodata areas are unknown. Train and validation predictions must not be reported as held-out performance.',
        'Historical OSM mapping is incomplete. © OpenStreetMap contributors, ODbL 1.0.']}
(dest/'README.json').write_text(json.dumps(audit,indent=2));print(json.dumps(audit,indent=2))
