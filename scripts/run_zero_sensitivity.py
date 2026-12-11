"""Three fixed development-only fits under the alternative zero-value policy."""
import json,hashlib
from pathlib import Path
import numpy as np,joblib
from scipy.stats import spearmanr
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import average_precision_score,roc_auc_score
from research_models import TrainTransform
out=Path('outputs/zero_sensitivity_v1');out.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=Path('data/processed/zero_sensitivity_v1/development_features.npz');g=np.load(source)
assert set(g['split'])=={'train','validation'}
identity={'script_sha256':sha(__file__),'config_sha256':sha('configs/zero_sensitivity_v1.json'),'features_sha256':sha(source)}
if (out/'identity.json').exists():assert json.loads((out/'identity.json').read_text())==identity
else:(out/'identity.json').write_text(json.dumps(identity,indent=2))
cfg=json.loads(Path('configs/experiment_hokkaido_v1.json').read_text());train=g['split']=='train';val=g['split']=='validation'
prep=TrainTransform().fit(g['X'][train]);x=prep.transform(g['X'][train]);v=prep.transform(g['X'][val]);runs=[];preds=[];baselines=[]
for seed in cfg['seeds']:
    record=out/(str(seed)+'.json');predpath=out/(str(seed)+'_validation.npy')
    if record.exists():r=json.loads(record.read_text());p=np.load(predpath)
    else:
        model=RandomForestClassifier(**cfg['random_forest'],random_state=seed);model.fit(x,g['y'][train]);p=model.predict_proba(v)[:,1]
        modelpath=out/(str(seed)+'.joblib');joblib.dump(model,modelpath,compress=3);np.save(predpath,p)
        r={'seed':seed,'validation_AP':float(average_precision_score(g['y'][val],p)),'model_sha256':sha(modelpath),'preprocessor':prep.state(),'test_evaluated':False}
        record.write_text(json.dumps(r,indent=2));print(json.dumps(r|{'preprocessor':'saved'}),flush=True)
    runs.append(r);preds.append(p);baselines.append(np.load(f'outputs/hokkaido_experiment_v1/random_forest__terrain_insar__{seed}_validation.npy'))
p=np.mean(preds,axis=0);base=np.mean(baselines,axis=0);y=g['y'][val]
report={'status':'Exploratory development-only zero-encoding sensitivity','training_cells':int(train.sum()),'validation_cells':int(val.sum()),
    'alternative_mean_seed_AP':float(np.mean([r['validation_AP'] for r in runs])),
    'alternative_ensemble_AP':float(average_precision_score(y,p)),'baseline_ensemble_AP':float(average_precision_score(y,base)),
    'alternative_ensemble_ROC_AUC':float(roc_auc_score(y,p)),
    'mean_absolute_validation_score_change':float(np.abs(p-base).mean()),'score_rank_correlation':float(spearmanr(p,base).statistic),
    'test_evaluated':False,'baseline_policy_changed':False,'interpretation':'Neither convention is confirmed by this comparison. Do not select raster semantics using label-based performance.'}
(out/'results.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
