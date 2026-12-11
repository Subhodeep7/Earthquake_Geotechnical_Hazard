"""Audit development graph signal without fitting models or scoring the test set."""
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from sklearn.metrics import average_precision_score, brier_score_loss

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT/'outputs/hokkaido_experiment_v1'
CFG = ROOT/'configs/graph_diagnostic_v1.json'
cfg = json.loads(CFG.read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
protected = {name: sha(EXP/name) for name in ['selection_lock.json','test_predictions.npz','test_results.json']}
g = np.load(ROOT/'data/processed/hokkaido_v1/graph_raw.npz', allow_pickle=False)
edges = g['edge_index']
assert np.all(g['split'][edges[0]] == g['split'][edges[1]])
assert not np.any(edges[0] == edges[1])
assert len(set(map(tuple, edges.T))) == edges.shape[1]
assert set(map(tuple, edges.T)) == set(map(tuple, edges[::-1].T))
summary, views = {}, {}
for partition in cfg['graph_summary_partitions']:
    ids = np.flatnonzero(g['split'] == partition)
    lookup = np.full(len(g['y']), -1, dtype=int); lookup[ids] = np.arange(len(ids))
    mapped = lookup[edges]; mapped = mapped[:, (mapped >= 0).all(axis=0)]
    u,v = mapped[:, mapped[0] < mapped[1]]
    y = g['y'][ids]; degree = np.bincount(mapped[0], minlength=len(ids))
    adjacency = coo_matrix((np.ones(mapped.shape[1]), mapped), shape=(len(ids),len(ids))).tocsr()
    ncomp, component = connected_components(adjacency, directed=False)
    boundary = np.zeros(len(ids), dtype=bool)
    cross = y[u] != y[v]; boundary[u[cross]] = True; boundary[v[cross]] = True
    counts = np.bincount(component)
    summary[partition] = {'nodes': len(ids), 'undirected_edges': len(u), 'components': int(ncomp),
        'largest_component_nodes': int(counts.max()), 'isolated_nodes': int((degree==0).sum()),
        'degree_histogram': {str(d): int((degree==d).sum()) for d in np.unique(degree)},
        'same_label_edge_fraction': float((~cross).mean()),
        'opposite_label_edges': int(cross.sum()), 'boundary_nodes': int(boundary.sum()),
        'positive_positive_edges': int(((y[u]==1)&(y[v]==1)).sum()),
        'negative_negative_edges': int(((y[u]==0)&(y[v]==0)).sum())}
    assert len(u)*2 == mapped.shape[1]
    views[partition] = (ids, y, u, v, degree, boundary)

ids,y,u,v,degree,boundary = views['train']
blocks = g['block'][ids]; block_ids = [np.flatnonzero(blocks==b) for b in np.unique(blocks)]
rng = np.random.default_rng(cfg['seed']); null = []
for _ in range(cfg['permutations']):
    permuted = y.copy()
    for ix in block_ids: permuted[ix] = rng.permutation(y[ix])
    null.append(float((permuted[u]==permuted[v]).mean()))
null = np.array(null)
homophily = {'observed': summary['train']['same_label_edge_fraction'],
    'within_block_permutation_mean': float(null.mean()),
    'within_block_permutation_95_percent_band': np.percentile(null,[2.5,97.5]).tolist(),
    'observed_minus_null_mean': float(summary['train']['same_label_edge_fraction']-null.mean()),
    'interpretation': 'Descriptive clustering relative to shuffled within-block labels, not evidence of causal graph utility or a calibrated spatial hypothesis test.'}

ids,y,u,v,degree,boundary = views['validation']
pred = {}; hashes = {}
lock = json.loads((EXP/'selection_lock.json').read_text())
for model in ['mlp','gcn']:
    paths = [EXP/f'{model}__terrain_insar__{seed}_validation.npy' for seed in [2026,2027,2028]]
    pred[model] = np.mean([np.load(p,allow_pickle=False) for p in paths],axis=0)
    assert pred[model].shape == y.shape and np.isfinite(pred[model]).all()
    expected = lock['comparisons'][model+'__terrain_insar']['ensemble_validation']['average_precision']
    assert abs(average_precision_score(y,pred[model])-expected)<1e-12
    hashes.update({p.name:sha(p) for p in paths})
slices = {}
for name,mask in {'boundary':boundary,'interior_with_neighbours':(~boundary)&(degree>0),'isolated':degree==0}.items():
    target = y[mask]
    row = {'nodes': int(mask.sum()), 'positives': int(target.sum()),
           'prevalence': float(target.mean()) if len(target) else None, 'models': {}}
    if len(target):
        for model,p in pred.items():
            row['models'][model] = {'AP':float(average_precision_score(target,p[mask])) if len(np.unique(target))==2 else None,
                'Brier_uncalibrated':float(brier_score_loss(target,p[mask]))}
        row['GCN_minus_MLP_Brier'] = row['models']['gcn']['Brier_uncalibrated']-row['models']['mlp']['Brier_uncalibrated']
    slices[name] = row
assert sum(r['nodes'] for r in slices.values()) == len(y)
assert all(sha(EXP/name)==digest for name,digest in protected.items())
result = {'config':cfg, 'graph_summary':summary, 'training_homophily':homophily,
    'validation_slices':slices, 'source_prediction_hashes':hashes,
    'script_sha256':sha(__file__), 'config_sha256':sha(CFG),
    'cohort_sha256':sha(ROOT/'data/processed/hokkaido_v1/graph_raw.npz'),
    'models_fitted':0, 'test_predictions_scored':False, 'primary_artifacts_unchanged':True}
(ROOT/'reports/graph_signal_diagnostic.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'graph_summary':summary,'training_homophily':homophily,'validation_slices':slices},indent=2))
