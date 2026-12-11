"""Verify immutable experiment and GIS consistency without refitting models."""
import sys,json,hashlib,platform,importlib.metadata as metadata
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import numpy as np
import rasterio
from sklearn.metrics import average_precision_score
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
p=Path('outputs/hokkaido_experiment_v1');lock=json.loads((p/'selection_lock.json').read_text());result=json.loads((p/'test_results.json').read_text())
assert lock['config_sha256']==sha('configs/experiment_hokkaido_v1.json')
assert lock['cohort_sha256']==sha('data/processed/hokkaido_v1/graph_raw.npz')
assert lock['runner_sha256']==sha('scripts/run_experiment.py') and lock['models_code_sha256']==sha('scripts/research_models.py')
assert result['selection_lock_sha256']==sha(p/'selection_lock.json')
assert len(lock['model_hashes'])==30 and len(result['comparisons'])==12
for key,digest in lock['model_hashes'].items():
    r=json.loads((p/(key+'.json')).read_text());assert sha(r['model_file'])==digest
pred=np.load(p/'test_predictions.npz');assert len(pred['y'])==1353
for key in result['comparisons']:
    scores=pred[key];assert np.isfinite(scores).all() and ((scores>=0)&(scores<=1)).all()
    assert abs(average_precision_score(pred['y'],scores)-result['comparisons'][key]['ensemble']['average_precision'])<1e-10
cells=json.loads(Path('outputs/gis/heldout_scores.geojson').read_text())['features'];assert len(cells)==1353
assert all(f['properties']['split']=='test' and f['properties']['prediction_role']=='held_out_evaluation' for f in cells)
assert np.allclose([f['properties']['selected_score'] for f in cells],pred[result['selected']],atol=1e-7)
with rasterio.open('outputs/gis/heldout_scores.tif') as ds:
    a=ds.read(1,masked=True);assert a.count()>0 and a.min()>=0 and a.max()<=1
    assert ds.crs.to_epsg()==32654 and ds.nodata==-9999
for name in ('research_report.md','model_results.png','hazard_map.png','hokkaido_inputs.png','model_comparison.csv'):
    assert (Path('reports')/name).stat().st_size>100
packages=['numpy','shapely','rasterio','pyproj','pyshp','torch','scikit-learn','scipy','matplotlib','joblib','requests']
environment={'python':sys.version,'platform':platform.platform(),'packages':{name:metadata.version(name) for name in packages},'training_device':'CPU; two threads'}
Path('reports/environment.json').write_text(json.dumps(environment,indent=2))
manifest={str(f).replace('\\','/'):sha(f) for folder in ('scripts','configs','outputs','reports') for f in Path(folder).rglob('*')
          if f.is_file() and '__pycache__' not in f.parts and f.name not in ('release_manifest.json','release_validation.json')}
Path('reports/release_manifest.json').write_text(json.dumps(manifest,indent=2))
report={'passed':True,'locked_models':30,'prescribed_comparisons':12,'heldout_cells':1353,
    'model_and_code_hashes_match':True,'saved_prediction_metrics_match':True,'gis_scores_match_saved_test_predictions':True,
    'test_models_refitted':False,'manifest_files':len(manifest),
    'unresolved':['Road archive is January 2018; no road damage validation','Single earthquake and seven test blocks','Raster CRS and exact-zero assumptions require provider confirmation']}
Path('reports/release_validation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
