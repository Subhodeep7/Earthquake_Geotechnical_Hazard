"""Scientific diagnostic figures; all panels describe inputs, not predictions."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import json
import numpy as np
import rasterio
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root=Path('data/processed')
with rasterio.open(root/'terrain_palu_v1/terrain.tif') as ds:
    terrain=ds.read(masked=True);extent=[ds.bounds.left/1000,ds.bounds.right/1000,ds.bounds.bottom/1000,ds.bounds.top/1000]
with rasterio.open(root/'terrain_palu_v1/survey_mask.tif') as ds:inside=ds.read(1)>0
with rasterio.open(root/'licsar_palu_v1/radar.tif') as ds:radar=ds.read(masked=True)
g=np.load(root/'cohort_palu_v1/graph_raw.npz',allow_pickle=False)
fig,axes=plt.subplots(1,3,figsize=(15,6),layout='constrained')
for ax,a,title,cmap in [(axes[0],terrain[1],'Terrain slope (degrees)','terrain'),
                        (axes[1],radar[0],'120-day interferometric coherence','viridis')]:
    data=np.ma.masked_where(~inside,a)
    kwargs={'vmin':0,'vmax':.3} if ax is axes[1] else {'vmin':0,'vmax':60}
    im=ax.imshow(data,extent=extent,cmap=cmap,**kwargs)
    fig.colorbar(im,ax=ax,shrink=.65,extend='max');ax.set_title(title)
colors={'train':'#2376a5','validation':'#e29f31','test':'#8752a3'}
for split,color in colors.items():
    selected=g['split']==split;xy=g['xy'][selected]/1000
    axes[2].scatter(xy[:,0],xy[:,1],s=4,marker='s',color=color,label=split)
pos=g['xy'][g['y']==1]/1000
axes[2].scatter(pos[:,0],pos[:,1],s=3,color='black',label='Mapped-failure cells')
axes[2].set_title('Frozen geographic splits and excluded buffers');axes[2].legend(fontsize=8,loc='upper right')
for ax in axes:
    ax.set_aspect('equal');ax.set_xlabel('UTM 50S easting (km)');ax.set_ylabel('UTM 50S northing (km)')
fig.suptitle('Palu research inputs — no trained predictions',fontsize=15)
fig.savefig('reports/prepared_inputs.png',dpi=170);plt.close(fig)
