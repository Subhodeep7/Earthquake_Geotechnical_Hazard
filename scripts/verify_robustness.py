"""Independent artifact checks for sensitivity and external-inventory preparation."""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import numpy as np
from sklearn.metrics import average_precision_score
from shapely.geometry import shape
from research_models import TrainTransform

sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
base=np.load('data/processed/hokkaido_v1/graph_raw.npz');dev=np.load('data/processed/zero_sensitivity_v1/development_features.npz');ids=dev['node_ids']
assert len(ids)==5120 and not (base['split'][ids]=='test').any()
assert np.array_equal(dev['X'][:,:30],base['X'][ids,:30])
assert np.array_equal(dev['y'],base['y'][ids]) and np.array_equal(dev['split'],base['split'][ids])
p=Path('outputs/zero_sensitivity_v1');identity=json.loads((p/'identity.json').read_text());results=json.loads((p/'results.json').read_text())
assert identity['features_sha256']==sha('data/processed/zero_sensitivity_v1/development_features.npz')
assert identity['script_sha256']==sha('scripts/run_zero_sensitivity.py')
assert identity['config_sha256']==sha('configs/zero_sensitivity_v1.json')
train=dev['split']=='train';val=dev['split']=='validation';prep=TrainTransform().fit(dev['X'][train]).state();preds=[]
for seed in (2026,2027,2028):
    r=json.loads((p/(str(seed)+'.json')).read_text());assert r['model_sha256']==sha(p/(str(seed)+'.joblib'))
    assert r['preprocessor']==prep and not r['test_evaluated']
    prediction=np.load(p/(str(seed)+'_validation.npy'));assert len(prediction)==825
    assert abs(average_precision_score(dev['y'][val],prediction)-r['validation_AP'])<1e-10;preds.append(prediction)
assert abs(average_precision_score(dev['y'][val],np.mean(preds,axis=0))-results['alternative_ensemble_AP'])<1e-10
k=Path('data/processed/kumamoto_inventory_v1');audit=json.loads((k/'audit.json').read_text());features=json.loads((k/'meshes.geojson').read_text())['features']
assert len(features)==audit['meshes']==80541
assert len({f['properties']['mesh_id'] for f in features})==len(features)
assert sum(f['properties']['label'] for f in features)==audit['positive_union']==1268
assert all(shape(f['geometry']).is_valid and not shape(f['geometry']).is_empty for f in features)
report={'passed':True,'alternative_development_cells':5120,'alternative_models_verified':3,'test_cells_used':0,
    'train_only_transforms_verified':True,'external_inventory_meshes':80541,'external_inventory_positive':1268,
    'external_model_performance_evaluated':False,'external_protocol_metadata_gate_passed':False}
Path('reports/robustness_validation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
