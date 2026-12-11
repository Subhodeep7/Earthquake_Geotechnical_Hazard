"""Plot descriptive development diagnostics, with subgroup prevalence visible."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

root=Path(__file__).resolve().parents[1]
r=json.loads((root/'reports/graph_signal_diagnostic.json').read_text())
h=r['training_homophily']
fig,axes=plt.subplots(1,2,figsize=(11,4.6),layout='constrained')
ax=axes[0]
values=[h['observed'],h['within_block_permutation_mean']]
ax.bar([0,1],values,color=['#444444','#bbbbbb'],edgecolor='black',width=.6)
lo,hi=h['within_block_permutation_95_percent_band'];mu=values[1]
ax.errorbar([1],[mu],yerr=[[mu-lo],[hi-mu]],color='black',capsize=6,fmt='none')
ax.set(xticks=[0,1],xticklabels=['Observed labels','Within-block shuffled'],ylim=(0,1),
       ylabel='Fraction of edges with equal labels',title='Training graph: local label clustering')
for i,v in enumerate(values):ax.text(i,v+.025,f'{v:.3f}',ha='center')
ax.text(.5,.12,'1,000 permutations; descriptive 95% band\nBlock prevalence and topology held fixed',
        transform=ax.transAxes,ha='center',fontsize=9,bbox=dict(facecolor='white',edgecolor='none',alpha=.95,pad=5))
ax=axes[1];names=['boundary','interior_with_neighbours'];x=np.arange(2)
for offset,model,color,hatch in [(-.18,'mlp','#bbbbbb',''),(.18,'gcn','#555555','//')]:
    vals=[r['validation_slices'][n]['models'][model]['AP'] for n in names]
    ax.bar(x+offset,vals,width=.34,label=model.upper(),color=color,hatch=hatch,edgecolor='black')
    for i,v in enumerate(vals):ax.text(i+offset,v+.018,f'{v:.3f}',ha='center',fontsize=9)
ax.set(xticks=x,xticklabels=['Mixed-label neighbours\nn=365; positive fraction=0.504',
                           'Same-label neighbours\nn=460; positive fraction=0.267'],
       ylim=(0,1.17),ylabel='Average precision',title='Validation: compare models within each group')
ax.legend(loc='upper left',fontsize=9)
fig.suptitle('Exploratory development diagnostics: no test scoring or retraining\nLabel-defined groups are diagnostic only; AP differs with prevalence',fontsize=11)
fig.savefig(root/'reports/graph_signal_diagnostic.png',dpi=200)
fig.savefig(root/'reports/graph_signal_diagnostic.svg')
plt.close(fig)
