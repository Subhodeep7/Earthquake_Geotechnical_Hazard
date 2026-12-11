"""Geographic influence of saved development predictions; no model loading/fitting."""
import hashlib
import json
from pathlib import Path
import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / 'outputs/hokkaido_experiment_v1'
CFG = ROOT / 'configs/validation_influence_v1.json'
cfg = json.loads(CFG.read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
protected = {p.name: sha(p) for p in [EXP/'selection_lock.json', EXP/'test_results.json', EXP/'test_predictions.npz']}
g = np.load(ROOT/'data/processed/hokkaido_v1/graph_raw.npz', allow_pickle=False)
ids = np.flatnonzero(g['split'] == 'validation')
y, blocks = g['y'][ids], g['block'][ids]
assert len(ids) == 825 and len(np.unique(blocks)) == 6
keys = sorted({key for pair in cfg['pairs'] for key in pair})
pred, hashes = {}, {}
for key in keys:
    paths = [EXP/f'{key}__{seed}_validation.npy' for seed in [2026, 2027, 2028]]
    arrays = [np.load(p, allow_pickle=False) for p in paths]
    assert all(a.shape == y.shape and np.isfinite(a).all() and ((a>=0)&(a<=1)).all() for a in arrays)
    pred[key] = np.mean(arrays, axis=0)
    hashes.update({p.name: sha(p) for p in paths})

def score(mask):
    target = y[mask]
    both = len(np.unique(target)) == 2
    return {'cells': int(mask.sum()), 'positive': int(target.sum()),
            'prevalence': float(target.mean()), 'models': {
                key: {'average_precision': float(average_precision_score(target, p[mask])) if both else None,
                      'roc_auc': float(roc_auc_score(target, p[mask])) if both else None,
                      'brier_score_uncalibrated': float(brier_score_loss(target, p[mask]))}
                for key, p in pred.items()}}

full = score(np.ones(len(y), dtype=bool))
lock = json.loads((EXP/'selection_lock.json').read_text())
for key in keys:
    expected = lock['comparisons'][key]['ensemble_validation']['average_precision']
    assert abs(full['models'][key]['average_precision'] - expected) < 1e-12, key
rows = []
for block in np.unique(blocks):
    rows.append({'block': str(block), 'within_block': score(blocks == block),
                 'remaining_blocks': score(blocks != block)})
contrasts = {}
assert sum(row['within_block']['cells'] for row in rows) == len(y)
assert sum(row['within_block']['positive'] for row in rows) == int(y.sum())
for a, b in cfg['pairs']:
    delta = lambda r: r['models'][a]['average_precision'] - r['models'][b]['average_precision']
    differences = [delta(r['remaining_blocks']) for r in rows]
    contrasts[f'{a} minus {b}'] = {'pooled_AP_difference': delta(full),
        'leave_one_block_out_AP_difference_range': [min(differences), max(differences)],
        'positive_differences': sum(d > 0 for d in differences),
        'negative_differences': sum(d < 0 for d in differences),
        'zero_differences': sum(d == 0 for d in differences)}
assert all(sha(EXP/name) == digest for name, digest in protected.items())
report = {'status': cfg['status'], 'policy': cfg['policy'], 'validation_cells': len(ids),
    'validation_blocks': len(rows), 'full_validation': full, 'blocks': rows, 'contrasts': contrasts,
    'source_prediction_hashes': hashes, 'config_sha256': sha(CFG), 'script_sha256': sha(__file__),
    'cohort_sha256': sha(ROOT/'data/processed/hokkaido_v1/graph_raw.npz'),
    'primary_artifacts_unchanged': True, 'models_refitted': 0, 'test_predictions_scored': False,
    'limitations': 'Previously used validation data; descriptive influence analysis, not independent replication or confidence intervals. AP depends on prevalence. Brier scores are uncalibrated.'}
out = ROOT/'reports/validation_influence.json'
out.write_text(json.dumps(report, indent=2)+'\n')
lines = ['# Geographic stability of development results', '', report['status']+'.', '',
    'Saved seed predictions were averaged for five fixed models across 825 validation cells in six blocks. Each block was scored separately and removed once from pooled scoring. No models were retrained and no test predictions were scored.', '',
    '| Comparison | Pooled validation AP difference | Range after excluding one block | Positive / negative contrasts |',
    '|---|---:|---:|---:|']
for name, r in contrasts.items():
    low, high = r['leave_one_block_out_AP_difference_range']
    lines.append(f"| {name} | {r['pooled_AP_difference']:+.4f} | [{low:+.4f}, {high:+.4f}] | {r['positive_differences']} / {r['negative_differences']} |")
lines += ['', '## Block composition', '', '| Block | Cells | Positive cells | Prevalence |', '|---|---:|---:|---:|']
for row in rows:
    r = row['within_block']
    lines.append(f"| {row['block']} | {r['cells']} | {r['positive']} | {r['prevalence']:.3f} |")
lines += ['', '## Interpretation limits', '', report['limitations'], '',
    'A contrast changing sign indicates geographic sensitivity, not proof that either model is universally better. Consistently positive differences across these six overlapping subsets do not constitute six independent replications. Single-class block AP and ROC-AUC are undefined here and stored as null. Full numeric results and source hashes are in validation_influence.json.', '',
    'Primary model selection, thresholds and held-out results remain unchanged.']
(ROOT/'reports/validation_influence.md').write_text('\n'.join(lines)+'\n')
print(json.dumps({'contrasts': contrasts, 'primary_artifacts_unchanged': True}, indent=2))
