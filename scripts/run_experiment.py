"""Two-stage experiment: validation selection first, held-out evaluation later."""
import argparse,copy,hashlib,json,random,time
from pathlib import Path
import joblib
import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import average_precision_score,roc_auc_score,precision_recall_curve,precision_score,recall_score,f1_score,confusion_matrix,brier_score_loss
from research_models import TrainTransform,SmallNet,feature_indices,local_edges,normalized_adjacency

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def choose_threshold(y,p):
    precision,recall,thresholds=precision_recall_curve(y,p)
    f=2*precision[:-1]*recall[:-1]/np.maximum(precision[:-1]+recall[:-1],1e-12)
    best=np.flatnonzero(np.isclose(f,f.max(),rtol=0,atol=1e-12))[-1]
    return float(thresholds[best])
def metrics(y,p,threshold):
    binary=p>=threshold
    top=max(1,int(np.ceil(.1*len(y))));rank=np.argsort(-p,kind='stable')[:top]
    return {'average_precision':float(average_precision_score(y,p)),
            'roc_auc':float(roc_auc_score(y,p)),'precision':float(precision_score(y,binary,zero_division=0)),
            'recall':float(recall_score(y,binary,zero_division=0)),'f1':float(f1_score(y,binary,zero_division=0)),
            'brier_score_uncalibrated':float(brier_score_loss(y,p)),
            'positive_recall_top_10_percent_cells':float(y[rank].sum()/max(y.sum(),1)),
            'threshold':threshold,'confusion_matrix_tn_fp_fn_tp':confusion_matrix(y,binary,labels=[0,1]).ravel().tolist()}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['develop','evaluate']);args=parser.parse_args()
    configpath=Path('configs/experiment_hokkaido_v1.json');cfg=json.loads(configpath.read_text());out=Path(cfg['output'])
    out.mkdir(parents=True,exist_ok=True);(out/'models').mkdir(exist_ok=True)
    cohort=Path(cfg['cohort']);identity={'config_sha256':sha(configpath),'cohort_sha256':sha(cohort/'graph_raw.npz'),
        'runner_sha256':sha(__file__),'models_code_sha256':sha(Path(__file__).with_name('research_models.py'))}
    identity_path=out/'identity.json'
    if identity_path.exists():assert json.loads(identity_path.read_text())==identity
    else:identity_path.write_text(json.dumps(identity,indent=2))
    g=np.load(cohort/'graph_raw.npz',allow_pickle=False);names=g['feature_names'];total=len(g['split']);edge=g['edge_index']
    torch.set_num_threads(cfg['neural']['threads']);torch.use_deterministic_algorithms(True)
    idx={s:np.flatnonzero(g['split']==s) for s in ('train','validation') if args.stage=='develop'}
    if args.stage=='develop':
        if (out/'selection_lock.json').exists():raise FileExistsError('Selection already locked')
        ytrain=g['y'][idx['train']];yval=g['y'][idx['validation']]
        adjacency={s:normalized_adjacency(local_edges(edge,ids,total),len(ids)) for s,ids in idx.items()}
        results=[]
        for group in cfg['feature_groups']:
            columns=feature_indices(names,group)
            Xtrain=g['X'][idx['train']][:,columns];Xval=g['X'][idx['validation']][:,columns]
            prep=TrainTransform().fit(Xtrain);train=prep.transform(Xtrain);val=prep.transform(Xval)
            for model_type in cfg['models']:
                seeds=[cfg['seeds'][0]] if model_type=='logistic' else cfg['seeds']
                for seed in seeds:
                    key=f'{model_type}__{group}__{seed}';result_path=out/(key+'.json');predpath=out/(key+'_validation.npy')
                    if result_path.exists():
                        result=json.loads(result_path.read_text());assert predpath.exists();results.append(result);continue
                    started=time.monotonic();random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
                    history=[]
                    if model_type in ('logistic','random_forest'):
                        model=(LogisticRegression(**cfg['logistic'],random_state=seed) if model_type=='logistic'
                               else RandomForestClassifier(**cfg['random_forest'],random_state=seed))
                        model.fit(train,ytrain);pred=model.predict_proba(val)[:,1]
                        modelpath=out/'models'/(key+'.joblib');joblib.dump(model,modelpath,compress=3)
                        best_epoch=None
                    else:
                        nc=cfg['neural'];model=SmallNet(train.shape[1],nc['hidden'],nc['dropout'],model_type=='gcn')
                        optimizer=torch.optim.AdamW(model.parameters(),lr=nc['learning_rate'],weight_decay=nc['weight_decay'])
                        tx=torch.from_numpy(train);vx=torch.from_numpy(val);ty=torch.tensor(ytrain,dtype=torch.float32)
                        weight=torch.tensor(float((ytrain==0).sum()/(ytrain==1).sum()))
                        lossfn=torch.nn.BCEWithLogitsLoss(pos_weight=weight)
                        best=-1;stale=0;best_epoch=0;best_state=None
                        for epoch in range(1,nc['max_epochs']+1):
                            model.train();optimizer.zero_grad();logits=model(tx,adjacency['train']);loss=lossfn(logits,ty)
                            if not torch.isfinite(loss):raise ValueError('Nonfinite loss')
                            loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),5);optimizer.step()
                            model.eval()
                            with torch.no_grad():pred=torch.sigmoid(model(vx,adjacency['validation'])).numpy()
                            ap=average_precision_score(yval,pred);history.append({'epoch':epoch,'loss':float(loss.item()),'validation_ap':float(ap)})
                            if ap>best+nc['minimum_improvement']:
                                best=ap;best_state=copy.deepcopy(model.state_dict());best_epoch=epoch;stale=0
                            else:stale+=1
                            if stale>=nc['patience']:break
                        model.load_state_dict(best_state);model.eval()
                        with torch.no_grad():pred=torch.sigmoid(model(vx,adjacency['validation'])).numpy()
                        modelpath=out/'models'/(key+'.pt');torch.save(best_state,modelpath)
                    threshold=choose_threshold(yval,pred);np.save(predpath,pred)
                    result={'key':key,'model':model_type,'feature_group':group,'seed':seed,'columns':columns,
                            'preprocessor':prep.state(),'model_file':str(modelpath),'model_sha256':sha(modelpath),
                            'best_epoch':best_epoch,'validation':metrics(yval,pred,threshold),'history':history,
                            'seconds':time.monotonic()-started,'test_evaluated':False}
                    result_path.write_text(json.dumps(result,indent=2));results.append(result)
                    print(json.dumps({'run':key,'validation_ap':result['validation']['average_precision'],'epoch':best_epoch,'seconds':round(result['seconds'],2)}),flush=True)
                    (out/'progress.json').write_text(json.dumps({'completed':len(results),'stage':'development','last_run':key},indent=2))
        combos={}
        for group in cfg['feature_groups']:
            for model in cfg['models']:
                runs=[r for r in results if r['feature_group']==group and r['model']==model]
                p=np.mean([np.load(out/(r['key']+'_validation.npy')) for r in runs],axis=0)
                threshold=choose_threshold(yval,p)
                combos[f'{model}__{group}']={'runs':[r['key'] for r in runs],'mean_seed_validation_ap':float(np.mean([r['validation']['average_precision'] for r in runs])),
                                           'ensemble_validation':metrics(yval,p,threshold),'threshold':threshold}
        selected=max(combos,key=lambda k:combos[k]['mean_seed_validation_ap'])
        lock={**identity,'selection_rule':cfg['selection_metric'],'selected':selected,'comparisons':combos,
              'model_hashes':{r['key']:r['model_sha256'] for r in results},'test_evaluated':False}
        (out/'selection_lock.json').write_text(json.dumps(lock,indent=2))
        print('Selection locked:',selected,flush=True)
    else:
        lock=json.loads((out/'selection_lock.json').read_text());assert all(lock[k]==v for k,v in identity.items())
        if (out/'test_results.json').exists():raise FileExistsError('Test already evaluated; no repeated selection')
        testidx=np.flatnonzero(g['split']=='test');y=g['y'][testidx]
        adj=normalized_adjacency(local_edges(edge,testidx,total),len(testidx));reports={};all_predictions={}
        for key,combo in lock['comparisons'].items():
            predictions=[];seedmetrics=[]
            for runkey in combo['runs']:
                record=json.loads((out/(runkey+'.json')).read_text());assert sha(record['model_file'])==lock['model_hashes'][runkey]
                x=TrainTransform.from_state(record['preprocessor']).transform(g['X'][testidx][:,record['columns']])
                if record['model'] in ('logistic','random_forest'):
                    model=joblib.load(record['model_file']);p=model.predict_proba(x)[:,1]
                else:
                    nc=cfg['neural'];model=SmallNet(x.shape[1],nc['hidden'],nc['dropout'],record['model']=='gcn')
                    model.load_state_dict(torch.load(record['model_file'],map_location='cpu',weights_only=True));model.eval()
                    with torch.no_grad():p=torch.sigmoid(model(torch.from_numpy(x),adj)).numpy()
                predictions.append(p);seedmetrics.append(metrics(y,p,record['validation']['threshold']))
            p=np.mean(predictions,axis=0);all_predictions[key]=p
            reports[key]={'ensemble':metrics(y,p,combo['threshold']),'seed_metrics':seedmetrics,
                          'seed_ap_std':float(np.std([m['average_precision'] for m in seedmetrics]))}
            print(key,'test_AP',round(reports[key]['ensemble']['average_precision'],4),flush=True)
        np.savez_compressed(out/'test_predictions.npz',node_ids=testidx,y=y,block=g['block'][testidx],**all_predictions)
        report={'selection_lock_sha256':sha(out/'selection_lock.json'),'selected':lock['selected'],
                'test_nodes':len(y),'test_positive':int(y.sum()),'test_prevalence':float(y.mean()),'comparisons':reports,
                'test_evaluation_policy':'Once after locked validation selection. All predeclared comparisons reported.'}
        (out/'test_results.json').write_text(json.dumps(report,indent=2))

if __name__=='__main__':main()
