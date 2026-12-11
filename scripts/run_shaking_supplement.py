"""Nine cheap exploratory RF fits, strictly no test inference or threshold changes."""
import json,hashlib,time
from pathlib import Path
import numpy as np,joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import average_precision_score,roc_auc_score
from research_models import TrainTransform,feature_indices
cfgpath=Path('configs/shaking_supplement_v1.json');cfg=json.loads(cfgpath.read_text())
out=Path('outputs/shaking_supplement_v1');out.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
identity={'config_sha256':sha(cfgpath),'script_sha256':sha(__file__),'cohort_sha256':sha('data/processed/hokkaido_v1/graph_raw.npz'),
    'context_sha256':sha('data/processed/hokkaido_shaking_context_v1/context.npz')}
if (out/'identity.json').exists():assert json.loads((out/'identity.json').read_text())==identity
else:(out/'identity.json').write_text(json.dumps(identity,indent=2))
g=np.load('data/processed/hokkaido_v1/graph_raw.npz');ctx=np.load('data/processed/hokkaido_shaking_context_v1/context.npz');assert np.array_equal(g['mesh_id'],ctx['mesh_id'])
train=np.flatnonzero(g['split']=='train');val=np.flatnonzero(g['split']=='validation');cn=list(ctx['feature_names'])
def shaking(ids):
    x=ctx['X'][ids];return np.column_stack([x[:,cn.index('MMI')],np.log1p(x[:,cn.index('PGA')]),np.log1p(x[:,cn.index('PGV')])])
reports={}
for group in cfg['feature_groups']:
    columns=feature_indices(g['feature_names'],group.removesuffix('_shaking'))
    Xtrain=np.column_stack([g['X'][train][:,columns],shaking(train)]);Xval=np.column_stack([g['X'][val][:,columns],shaking(val)])
    prep=TrainTransform().fit(Xtrain);x=prep.transform(Xtrain);v=prep.transform(Xval);predictions=[];runs=[]
    for seed in cfg['seeds']:
        key=group+'__'+str(seed);path=out/(key+'.json');predpath=out/(key+'_validation.npy')
        if path.exists():r=json.loads(path.read_text());p=np.load(predpath)
        else:
            started=time.monotonic();model=RandomForestClassifier(**cfg['hyperparameters'],random_state=seed);model.fit(x,g['y'][train]);p=model.predict_proba(v)[:,1]
            modelpath=out/(key+'.joblib');joblib.dump(model,modelpath,compress=3);np.save(predpath,p)
            r={'seed':seed,'feature_group':group,'columns':columns,'preprocessor':prep.state(),'validation_AP':float(average_precision_score(g['y'][val],p)),
                'validation_ROC_AUC':float(roc_auc_score(g['y'][val],p)),'model_sha256':sha(modelpath),'seconds':time.monotonic()-started,'test_evaluated':False}
            path.write_text(json.dumps(r,indent=2));print(json.dumps({'run':key,'validation_AP':r['validation_AP']}),flush=True)
        runs.append(r);predictions.append(p)
    mean=np.mean(predictions,axis=0);reports[group]={'mean_seed_validation_AP':float(np.mean([r['validation_AP'] for r in runs])),
        'ensemble_validation_AP':float(average_precision_score(g['y'][val],mean)),
        'ensemble_validation_ROC_AUC':float(roc_auc_score(g['y'][val],mean)),
        'seed_validation_AP_std':float(np.std([r['validation_AP'] for r in runs]))}
report={'status':cfg['status'],'train_cells':len(train),'validation_cells':len(val),'validation_prevalence':float(g['y'][val].mean()),
    'comparisons':reports,'test_evaluated':False,'primary_selection_changed':False,'interpretation':cfg['interpretation']}
(out/'results.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
