"""GIS and descriptive development-only checks for separately stored shaking."""
import json
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.ticker import MaxNLocator,FormatStrFormatter

p=Path('data/processed/hokkaido_shaking_context_v1');ctx=np.load(p/'context.npz');g=np.load('data/processed/hokkaido_v1/graph_raw.npz')
assert np.array_equal(ctx['mesh_id'],g['mesh_id']);assert np.isfinite(ctx['X']).all()
cells=json.loads(Path('data/processed/hokkaido_v1/cells.geojson').read_text())['features'];names=list(ctx['feature_names'])
features=[]
for i,f in enumerate(cells):
    props={'mesh_id':str(ctx['mesh_id'][i]),'split':str(g['split'][i]),'shakemap_revision':'2018-11-06'}
    props.update({name+'_'+unit:float(ctx['X'][i,j]) for j,(name,unit) in enumerate(zip(ctx['feature_names'],ctx['units']))})
    features.append({'type':'Feature','geometry':f['geometry'],'properties':props})
(p/'context.geojson').write_text(json.dumps({'type':'FeatureCollection','features':features}))
train=g['split']=='train';pga=ctx['X'][:,names.index('PGA')];feature_names=list(g['feature_names']);correlations={}
for track in ('018','116','122'):
    for suffix in ('mean_m','valid_fraction'):
        feature='los_'+track+'_'+suffix;x=g['X'][:,feature_names.index(feature)];keep=train&np.isfinite(x)
        correlations[feature]={'training_cells':int(keep.sum()),'spearman_rho_with_PGA':float(spearmanr(x[keep],pga[keep]).statistic)}
report={'status':'Descriptive training-partition context only; not an adjusted model or causal test',
    'PGA_pctg_range_all_cells':[float(pga.min()),float(pga.max())],
    'MMI_range_all_cells':[float(ctx['X'][:,names.index('MMI')].min()),float(ctx['X'][:,names.index('MMI')].max())],
    'training_correlations':correlations,'test_labels_used':False,'model_or_threshold_changes':False}
Path('reports/shaking_context_audit.json').write_text(json.dumps(report,indent=2))
polys=[np.array(f['geometry']['coordinates'][0]) for f in cells]
fig,axes=plt.subplots(1,2,figsize=(11,6),layout='constrained')
for ax,name,title,cmap in zip(axes,['PGA','MMI'],['Peak ground acceleration (% g)','Modified Mercalli intensity'],['YlOrRd','plasma']):
    collection=PolyCollection(polys,array=ctx['X'][:,names.index(name)],cmap=cmap,edgecolors='none');ax.add_collection(collection)
    ax.set(xlim=(141.82,142.13),ylim=(42.575,42.925),title=title,xlabel='Longitude (°E)',ylabel='Latitude (°N)');ax.set_aspect(1/np.cos(np.deg2rad(42.75)))
    ax.xaxis.set_major_locator(MaxNLocator(3));ax.xaxis.set_major_formatter(FormatStrFormatter('%.2f'));fig.colorbar(collection,ax=ax,shrink=.65)
fig.suptitle('USGS ShakeMap context | 6 November 2018 revision\nCentroid interpolation from ~0.0167° grid; not a 250 m shaking measurement',fontsize=12)
fig.savefig('reports/shaking_context.png',dpi=180);plt.close(fig);print(json.dumps(report,indent=2))
