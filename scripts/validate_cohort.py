"""Independent split leakage and raster alignment audit; no model evaluation."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import json
import hashlib
import numpy as np
import rasterio
from scipy.spatial import cKDTree
from shapely.geometry import shape

root=Path('data/processed')
folder=root/'cohort_palu_v1'
audit=json.loads((folder/'audit.json').read_text())
assert hashlib.sha256((folder/'graph_raw.npz').read_bytes()).hexdigest()==audit['graph_sha256']
assert hashlib.sha256(Path('configs/cohort_v1.json').read_bytes()).hexdigest()==audit['config_sha256']
g=np.load(folder/'graph_raw.npz',allow_pickle=False)
X,y,splits,edges,xy=[g[k] for k in ('X','y','split','edge_index','xy')]
cells=json.loads((folder/'cells.geojson').read_text())['features']
assert X.shape[0]==len(y)==len(cells)==audit['nodes']
assert len(set(map(tuple,xy)))==len(xy)
assert set(np.unique(y))=={0,1}
assert np.isfinite(X[:,:7]).all()
assert not any('los' in x for x in g['feature_names'])
assert edges.shape[0]==2 and edges.min()>=0 and edges.max()<len(y)
assert np.all(splits[edges[0]]==splits[edges[1]])
assert np.allclose(np.linalg.norm(xy[edges[0]]-xy[edges[1]],axis=1),300)
edge_set=set(map(tuple,edges.T));assert all((j,i) in edge_set for i,j in edge_set)
members={};blocks={}
for cell in cells:
    props=cell['properties'];s=props['split']
    assert shape(cell['geometry']).is_valid
    blocks.setdefault((props['block_x'],props['block_y']),set()).add(s)
    for source_id in props['landslide_source_rows']:members.setdefault(source_id,set()).add(s)
assert all(len(v)==1 for v in members.values())
assert all(len(v)==1 for v in blocks.values())
distances={}
for a,b in [('train','validation'),('train','test'),('validation','test')]:
    distances[f'{a}_to_{b}_nearest_centers_m']=float(cKDTree(xy[splits==a]).query(xy[splits==b])[0].min())
    assert distances[f'{a}_to_{b}_nearest_centers_m']>=900-1e-6
paths=[root/'terrain_palu_v1'/f for f in ('terrain.tif','landcover_2017.tif','survey_mask.tif')]+[root/'licsar_palu_v1/radar.tif']
reference=None
for path in paths:
    with rasterio.open(path) as d:
        grid=(d.crs.to_epsg(),d.shape,tuple(d.transform))
        if reference is None:reference=grid
        assert grid==reference
with rasterio.open(paths[-1]) as d:
    radar=d.read(masked=True).filled(np.nan)
assert np.all((radar[0][np.isfinite(radar[0])]>=0)&(radar[0][np.isfinite(radar[0])]<=1))
valid=np.isfinite(radar[1])
assert np.all(radar[0][valid]>=.3)
assert np.all(np.isfinite(radar[2][valid]))
np.testing.assert_allclose(radar[1][valid],radar[2][valid]*(299792458/5.405e9)/(4*np.pi),rtol=1e-6)
report={'status':'passed','checks':['Frozen artifact/config hashes','All four rasters use identical projected grids',
    'No edges, blocks, or source landslide polygons cross splits','Reciprocal nearest-cell graph edges',
    'At least 600 m between cell boundaries across splits','Coherence bounds and phase conversion with missing masks'],
    'nearest_centers':distances,'minimum_class_count_passed':audit['split_minimum_count_passed'],
    'does_not_establish':['Predictive accuracy','Independent event generalization','Reliable displacement on failed ground']}
Path('reports/cohort_validation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
