"""Independent geometry, split and feature integrity audit (no model evaluation)."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import numpy as np
import rasterio
from scipy.spatial import cKDTree
from shapely.geometry import shape

p=Path('data/processed/hokkaido_v1');g=np.load(p/'graph_raw.npz');e=g['edge_index'];X=g['X'];s=g['split']
assert X.shape==(6473,42) and not np.isinf(X).any()
assert np.isfinite(X[:,:30]).all() and set(g['y'])=={0,1}
assert len(set(g['mesh_id']))==len(X)
assert (s[e[0]]==s[e[1]]).all()
assert set(map(tuple,e.T))==set(map(tuple,e[::-1].T))
assert not (e[0]==e[1]).any()
assert set(g['feature_names']).isdisjoint({'label','label_lidar','density','existence','x','y'})
grids=[]
for name in ('terrain.tif','landcover_2017.tif','insar.tif'):
    with rasterio.open(p/name) as ds:grids.append((ds.crs,ds.transform,ds.width,ds.height))
assert all(grid==grids[0] for grid in grids)
distances={}
for a,b in (('train','validation'),('train','test'),('validation','test')):
    assert set(g['block'][s==a]).isdisjoint(g['block'][s==b])
    distance=float(cKDTree(g['xy'][s==a]).query(g['xy'][s==b])[0].min())
    assert distance>1000
    distances[a+'_'+b]=distance
cells=json.loads((p/'cells.geojson').read_text())['features']
assert len(cells)==len(X) and all(shape(f['geometry']).is_valid for f in cells)
assert all(f['properties']['node_id']==i and f['properties']['label']==g['y'][i] for i,f in enumerate(cells))
report={'passed':True,'minimum_cross_split_centroid_distance_m':distances,'raster_grids_match':True,
        'cross_split_edges':0,'duplicate_mesh_ids':0,'nonfinite_terrain_features':0,'test_scores_inspected':False}
Path('reports/hokkaido_validation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
