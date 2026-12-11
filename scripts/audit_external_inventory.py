"""Source-stratified feasibility audit; no model inference or cohort selection."""
import sys, json, hashlib
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.deps'))
import numpy as np
from shapely.geometry import shape, box
from pyproj import Transformer
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

path=ROOT/'data/processed/kumamoto_inventory_v1/meshes.geojson'
probe=ROOT/'reports/kumamoto_feasibility_probe.json'
features=json.loads(path.read_text(encoding='utf-8'))['features']
headers=json.loads(probe.read_text())['observed_InSAR_products']
footprint=box(*headers[0]['bounds'])
assert all(h['bounds']==headers[0]['bounds'] for h in headers)
project=Transformer.from_crs(4326,32652,always_xy=True)
groups=defaultdict(lambda: {'cells':0,'positive':0,'slope_failure':0,'landslide':0,'both_types':0,
    'water_over_50_percent':0,'fully_inside_header_bounds':0,'positive_fully_inside_header_bounds':0,
    'positive_blocks':set(),'blocks':set()})
coords=[];labels=[];sources=[];mismatches=0;seen=set()
for f in features:
    p=f['properties'];key=p['mesh_id'];assert key not in seen;seen.add(key)
    a=p['source_org_slope_failure'];b=p['source_org_landslide']
    mismatches+=int(a!=b);source=a if a==b else a+' / '+b
    geom=shape(f['geometry']);assert geom.is_valid and not geom.is_empty
    c=geom.centroid;xx,yy=project.transform(c.x,c.y)
    block=f'{int(xx//5000)}_{int(yy//5000)}'
    r=groups[source];r['cells']+=1;r['positive']+=p['label']
    r['slope_failure']+=p['slope_failure'];r['landslide']+=p['landslide']
    r['both_types']+=int(p['slope_failure']==1 and p['landslide']==1)
    assert p['label']==int(p['slope_failure'] or p['landslide'])
    r['water_over_50_percent']+=int(p['water_percent']>50)
    inside=footprint.covers(geom)
    r['fully_inside_header_bounds']+=int(inside)
    r['positive_fully_inside_header_bounds']+=int(inside and p['label']==1)
    r['blocks'].add(block)
    if p['label']:r['positive_blocks'].add(block)
    coords.append((c.x,c.y));labels.append(p['label']);sources.append(source)
for r in groups.values():
    r['negative']=r['cells']-r['positive'];r['prevalence']=r['positive']/r['cells']
    r['blocks']=len(r['blocks']);r['positive_blocks']=len(r['positive_blocks'])
assert sum(r['cells'] for r in groups.values())==80541
assert sum(r['positive'] for r in groups.values())==1268
result={'status':'External inventory feasibility only; no new eligibility rule or model scoring',
    'source_groups':dict(groups),'source_disagreement_between_hazard_layers':mismatches,
    'header_bounds_interpretation':'Conditional on numeric header coordinates interpreted as longitude/latitude; NOT valid-pixel coverage and NOT datum confirmation',
    'survey_interpretation':'Published mesh extent is not proof of uniform field survey or verified stable negatives',
    'block_crs':'EPSG:32652','block_size_m':5000,
    'inventory_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
    'header_probe_sha256':hashlib.sha256(probe.read_bytes()).hexdigest(),
    'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'external_model_inference':False,'external_test_eligible':False}
(ROOT/'reports/external_inventory_strata.json').write_text(json.dumps(result,indent=2)+'\n')
xy=np.array(coords);y=np.array(labels);s=np.array(sources)
fig,axes=plt.subplots(1,2,figsize=(11,5),layout='constrained')
styles=[('#747474','o'),('#006b8f','^'),('#ba6a00','s')]
for i,org in enumerate(sorted(groups)):
    mask=s==org;color,marker=styles[i%len(styles)]
    axes[0].scatter(xy[mask,0],xy[mask,1],s=.25,c=color,marker=marker,rasterized=True)
    pos=mask&(y==1)
    axes[1].scatter(xy[pos,0],xy[pos,1],s=5,c=color,marker=marker,label=f'{org}: {pos.sum():,} positive cells',rasterized=True)
    axes[0].plot([],[],marker=marker,color=color,ls='',label=f'{org}: {mask.sum():,} cells')
for ax,title in zip(axes,['Published mesh extent by source','Positive inventory cells by source']):
    ax.set(xlabel='Longitude (degrees E)',ylabel='Latitude (degrees N)',title=title)
    ax.set_aspect(1/np.cos(np.deg2rad(33)))
    ax.legend(fontsize=8,loc='lower left')
    ax.tick_params(axis='x',labelrotation=25)
fig.suptitle('Kumamoto external inventory: source audit, not a prediction map\nBlank areas and zero labels do not certify stable ground',fontsize=11)
fig.savefig(ROOT/'reports/external_inventory_strata.png',dpi=200,bbox_inches='tight',pad_inches=.15)
plt.close(fig)
print(json.dumps(result,indent=2))
