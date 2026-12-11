"""Implemented scientific workflow, with explicit evaluation and scope boundaries."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,FancyArrowPatch
fig,ax=plt.subplots(figsize=(13,6));ax.set(xlim=(0,13),ylim=(0,6));ax.axis('off')
def box(x,y,w,h,title,text,color='#e4eff1'):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.08',facecolor=color,edgecolor='#47636b',linewidth=1))
    ax.text(x+w/2,y+h-.22,title,ha='center',va='top',fontsize=11,weight='bold')
    ax.text(x+w/2,y+h/2-.08,text,ha='center',va='center',fontsize=9,linespacing=1.5)
def arrow(a,b):ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=13,color='#47636b',linewidth=1.3))
box(.2,3.4,2.7,1.65,'Observed inputs','3 published InSAR tracks\nDSM + 2017 land cover\nIndependent GSI mesh labels')
box(3.5,3.4,2.7,1.65,'GIS preparation','Units, projection, missingness\n42 mesh-level predictors\n~250 m terrain graph')
box(6.8,3.4,2.7,1.65,'Spatial development','5 km blocks + border buffers\nTraining-only imputation\nRF / logistic / MLP / GCN')
box(10.1,3.4,2.7,1.65,'Locked evaluation','Validation model selection\nTest once; 7 spatial blocks\nPaired block uncertainty')
for x in (2.9,6.2,9.5):arrow((x,4.2),(x+.6,4.2))
box(.2,.8,3.5,1.55,'Development supplements','Shaking controls + zero-policy sensitivity\nTraining/validation only\nNo changes to primary test results','#f7edcf')
box(4.5,.8,3.6,1.55,'Historical infrastructure overlay','January 2018 road archive\nRoad/cell intersections with frozen scores\nNo road-damage labels','#e5eddf')
box(8.9,.8,3.8,1.55,'Research outputs','GIS scores + inspection candidates\nSource hashes, code and report\nExternal validation pending metadata','#e5eddf')
arrow((8.15,3.4),(2,2.35));arrow((11.4,3.4),(6.3,2.35));arrow((8.1,1.55),(8.9,1.55))
ax.text(6.5,5.65,'Implemented research workflow',ha='center',fontsize=18,weight='bold')
ax.text(6.5,.2,'Terrain nodes carry the GNN. Infrastructure is a downstream exposure layer; scores do not certify damage or route safety.',ha='center',fontsize=10)
fig.savefig('reports/method_workflow.png',dpi=180,bbox_inches='tight');plt.close(fig)
