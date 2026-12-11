"""Check new context and exposure layers against unchanged primary predictions."""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import numpy as np
from sklearn.metrics import average_precision_score
from shapely.geometry import shape
from shapely.ops import transform
from pyproj import Transformer

def main():
    g=np.load('data/processed/hokkaido_v1/graph_raw.npz');ctx=np.load('data/processed/hokkaido_shaking_context_v1/context.npz')
    assert np.array_equal(ctx['mesh_id'],g['mesh_id']) and ctx['X'].shape==(6473,6) and np.isfinite(ctx['X']).all()
    p=Path('outputs/hokkaido_road_exposure_v1');audit=json.loads((p/'audit.json').read_text())
    lockfile=Path('outputs/hokkaido_experiment_v1/selection_lock.json')
    assert audit['selection_lock_sha256']==hashlib.sha256(lockfile.read_bytes()).hexdigest()
    source=Path('data/raw/hokkaido_roads_20180101/roads.geojson');assert audit['source_roads_sha256']==hashlib.sha256(source.read_bytes()).hexdigest()
    cells={f['properties']['mesh_id']:f for f in json.loads(Path('outputs/gis/heldout_scores.geojson').read_text())['features']}
    segments=json.loads((p/'heldout_scored_segments.geojson').read_text())['features'];assert segments
    project=Transformer.from_crs(4326,32654,always_xy=True).transform
    length=0
    for f in segments:
        props=f['properties'];assert props['split']=='test' and props['damage_status']=='not_assessed'
        cell=cells[props['mesh_id']];assert props['selected_score']==cell['properties']['selected_score']
        geom=transform(project,shape(f['geometry']));poly=transform(project,shape(cell['geometry']))
        assert geom.is_valid and geom.length>0
        assert geom.difference(poly.buffer(.001)).length<.001
        assert abs(geom.length-props['length_m'])<.001
        assert props['inspection_candidate']==(props['selected_score']>=audit['threshold_from_validation'])
        length+=geom.length
    assert abs(length/1000-audit['scored_length_km_by_partition']['test'])<1e-6
    assert audit['unscored_road_geometry_length_km']>=0
    supp=Path('outputs/shaking_supplement_v1');identity=json.loads((supp/'identity.json').read_text());results=json.loads((supp/'results.json').read_text())
    assert not results['test_evaluated'] and not results['primary_selection_changed']
    assert identity['config_sha256']==hashlib.sha256(Path('configs/shaking_supplement_v1.json').read_bytes()).hexdigest()
    assert identity['script_sha256']==hashlib.sha256(Path('scripts/run_shaking_supplement.py').read_bytes()).hexdigest()
    val=g['split']=='validation';runs=list(supp.glob('*__202*.json'));assert len(runs)==9
    for path in runs:
        r=json.loads(path.read_text());assert not r['test_evaluated']
        assert r['model_sha256']==hashlib.sha256(path.with_suffix('.joblib').read_bytes()).hexdigest()
        prediction=np.load(path.with_name(path.stem+'_validation.npy'));assert len(prediction)==825
        assert abs(average_precision_score(g['y'][val],prediction)-r['validation_AP'])<1e-10
    report={'passed':True,'context_cells':6473,'context_fields':6,'heldout_road_segments':len(segments),
        'source_hashes_verified':True,'scores_match_locked_predictions':True,'segment_geometry_and_lengths_verified':True,
        'primary_models_retrained':False,'road_damage_validation':False,'development_only_supplement_models_verified':9,
        'remaining_limits':['Road archive is January 2018, not immediately pre-event.','Radar CRS and exact-zero semantics remain assumptions.','Cross-event protocol has not been executed.']}
    Path('reports/extensions_validation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
