"""Report frozen test predictions; paired spatial bootstrap, no model selection."""
import sys,json,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from sklearn.metrics import average_precision_score,precision_recall_curve

out=Path('outputs/hokkaido_experiment_v1');reports=Path('reports');reports.mkdir(exist_ok=True)
result=json.loads((out/'test_results.json').read_text());lock=json.loads((out/'selection_lock.json').read_text())
pred=np.load(out/'test_predictions.npz');y=pred['y'];blocks=np.unique(pred['block']);keys=list(result['comparisons'])
cfg=json.loads(Path('configs/experiment_hokkaido_v1.json').read_text());rng=np.random.default_rng(cfg['bootstrap']['seed'])
if (out/'uncertainty.json').exists():
    uncertainty=json.loads((out/'uncertainty.json').read_text())
else:
    boot={k:[] for k in keys};valid=0
    for _ in range(cfg['bootstrap']['replicates']):
        sample=np.concatenate([np.flatnonzero(pred['block']==b) for b in rng.choice(blocks,len(blocks),replace=True)])
        if len(np.unique(y[sample]))<2:continue
        valid+=1
        for k in keys:boot[k].append(average_precision_score(y[sample],pred[k][sample]))
    ci=lambda x:[float(v) for v in np.percentile(x,[2.5,97.5])]
    pairs=[('gcn__terrain_insar','mlp__terrain_insar')]+[(m+'__terrain_insar',m+'__terrain_availability') for m in cfg['models']]
    uncertainty={'unit':'spatial block','blocks':len(blocks),'valid_replicates':valid,
        'interpretation':'Descriptive percentile intervals; only seven held-out blocks, spatial dependence and one earthquake limit inference.',
        'ap_95_percent_interval':{k:ci(v) for k,v in boot.items()},
        'paired_ap_differences':{a+' minus '+b:{'difference':result['comparisons'][a]['ensemble']['average_precision']-result['comparisons'][b]['ensemble']['average_precision'],
            'interval':ci(np.array(boot[a])-np.array(boot[b]))} for a,b in pairs}}
    (out/'uncertainty.json').write_text(json.dumps(uncertainty,indent=2))
with (reports/'model_comparison.csv').open('w',newline='') as f:
    writer=csv.writer(f);writer.writerow(['model_features','validation_AP_mean_seed','test_AP_ensemble','AP_CI_low','AP_CI_high','test_ROC_AUC','precision','recall','F1','seed_AP_std'])
    for k in keys:
        r=result['comparisons'][k];m=r['ensemble']
        writer.writerow([k,lock['comparisons'][k]['mean_seed_validation_ap'],m['average_precision'],*uncertainty['ap_95_percent_interval'][k],m['roc_auc'],m['precision'],m['recall'],m['f1'],r['seed_ap_std']])

plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig,axes=plt.subplots(1,2,figsize=(12,5),layout='constrained')
models=cfg['models'];groups=cfg['feature_groups'];colors=['#6b8795','#d99c3b','#157f83']
for j,group in enumerate(groups):
    values=[result['comparisons'][m+'__'+group]['ensemble']['average_precision'] for m in models]
    axes[0].bar(np.arange(4)+(j-1)*.24,values,.23,label=group.replace('_',' + '),color=colors[j])
axes[0].axhline(y.mean(),color='gray',ls='--',label='Test prevalence')
axes[0].set(xticks=np.arange(4),xticklabels=['Logistic','Random forest','MLP','GCN'],ylabel='Average precision',ylim=(0,1.17),title='Held-out spatial test: fixed comparisons');axes[0].legend(fontsize=8,ncol=2,loc='upper center')
for model in models:
    key=model+'__terrain_insar';precision,recall,_=precision_recall_curve(y,pred[key])
    axes[1].plot(recall,precision,label=model.upper())
axes[1].axhline(y.mean(),color='gray',ls='--');axes[1].set(xlabel='Recall',ylabel='Precision',xlim=(0,1),ylim=(0,1),title='Terrain + observed InSAR');axes[1].legend()
fig.savefig(reports/'model_results.png',dpi=180);plt.close(fig)

g=np.load('data/processed/hokkaido_v1/graph_raw.npz');cells=json.loads(Path('data/processed/hokkaido_v1/cells.geojson').read_text())['features']
polys=[np.array(f['geometry']['coordinates'][0]) for f in cells]
def panel(ax,values,title,cmap,vmin=None,vmax=None,ids=None):
    selected_polys=polys if ids is None else [polys[i] for i in ids]
    col=PolyCollection(selected_polys,array=np.asarray(values),cmap=cmap,edgecolors='none',clim=(vmin,vmax));ax.add_collection(col)
    ax.set(xlim=(141.82,142.13),ylim=(42.575,42.925));ax.set_aspect(1/np.cos(np.deg2rad(42.75)));ax.set_title(title);ax.set_xlabel('Longitude (°E)');ax.set_ylabel('Latitude (°N)')
    from matplotlib.ticker import MaxNLocator,FormatStrFormatter
    ax.xaxis.set_major_locator(MaxNLocator(3));ax.xaxis.set_major_formatter(FormatStrFormatter('%.2f'));return col
fig,axes=plt.subplots(1,3,figsize=(13,6),layout='constrained')
splitvalues=np.array([{'train':0,'validation':1,'test':2}[s] for s in g['split']])
from matplotlib.colors import ListedColormap
col=panel(axes[0],splitvalues,'Buffered spatial partitions',ListedColormap(['#799e78','#e1b450','#668eb9']),0,2)
cb=fig.colorbar(col,ax=axes[0],shrink=.6,ticks=[0,1,2]);cb.ax.set_yticklabels(['Train','Validation','Test'])
col=panel(axes[1],g['y'],'Inventory: mapped failure presence',ListedColormap(['#dddddd','#222222']),0,1);fig.colorbar(col,ax=axes[1],shrink=.6,ticks=[0,1])
ids=pred['node_ids'];col=panel(axes[2],pred[result['selected']],'Held-out scores: selected model','magma',0,1,ids);fig.colorbar(col,ax=axes[2],shrink=.6,label='Uncalibrated score')
fig.suptitle('2018 Hokkaido Eastern Iburi earthquake | ~250 m label support\nWhite areas are excluded or outside the displayed partition; they are not low hazard.',fontsize=12)
fig.savefig(reports/'hazard_map.png',dpi=180);plt.close(fig)

fig,axes=plt.subplots(1,3,figsize=(13,5),layout='constrained')
for ax,name,title,cmap in zip(axes,['slope_mean_deg','los_018_mean_m','los_018_valid_fraction'],['Mean slope (degrees)','Track 018 signed LOS (m)','Track 018 valid fraction'],['terrain','RdBu_r','viridis']):
    values=g['X'][:,list(g['feature_names']).index(name)]
    col=panel(ax,values,title,cmap);fig.colorbar(col,ax=ax,shrink=.6)
fig.suptitle('Prepared predictors | LOS sign retained from source; not vertical displacement')
fig.savefig(reports/'hokkaido_inputs.png',dpi=180);plt.close(fig)
print(json.dumps({'selected':result['selected'],'selected_test':result['comparisons'][result['selected']]['ensemble'],'uncertainty':uncertainty},indent=2))
