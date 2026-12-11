"""Post-hoc diagnostic slices of already frozen predictions; never retune."""
import json
from pathlib import Path
import numpy as np
from sklearn.metrics import average_precision_score,roc_auc_score
p=Path('outputs/hokkaido_experiment_v1');g=np.load('data/processed/hokkaido_v1/graph_raw.npz');test=np.load(p/'test_predictions.npz')
ids=test['node_ids'];result=json.loads((p/'test_results.json').read_text());y=test['y'];names=list(g['feature_names'])
valid=g['X'][ids][:,[names.index('los_'+track+'_valid_fraction') for track in ('018','116','122')]]
groups={'label_lidar_0':g['label_lidar'][ids]==0,'label_lidar_1':g['label_lidar'][ids]==1,
        'all_tracks_over_90_percent_available':(valid>.9).all(axis=1),'some_track_under_50_percent_available':(valid<.5).any(axis=1)}
groups.update({'block_'+b:test['block']==b for b in np.unique(test['block'])})
report={'status':'Exploratory post-hoc slices, no tuning or model reselection','subgroups':{}}
for name,mask in groups.items():
    n=int(mask.sum());positive=int(y[mask].sum());r={'n':n,'positive':positive,'prevalence':positive/n if n else None,'models':{}}
    if 0<positive<n:
        for key in result['comparisons']:
            r['models'][key]={'AP':float(average_precision_score(y[mask],test[key][mask])),'ROC_AUC':float(roc_auc_score(y[mask],test[key][mask]))}
    report['subgroups'][name]=r
(p/'diagnostics.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
