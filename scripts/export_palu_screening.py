"""Measured polygon-overlap screen from existing NITCON assets; no learned scores."""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
from shapely.geometry import shape
from shapely.ops import transform,unary_union
from pyproj import Transformer
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Patch

base=Path('data/processed/watkinson_2019_v1');out=Path('outputs/palu_infrastructure_screening');out.mkdir(parents=True,exist_ok=True)
source=base/'buildings_intersecting_domains.geojson';domainfile=base/'landslide_domains.geojson'
buildings=json.loads(source.read_text())['features'];domains=json.loads(domainfile.read_text())['features']
project=Transformer.from_crs(4326,32750,always_xy=True).transform
projected=[transform(project,shape(f['geometry'])) for f in domains];union=unary_union(projected)
for f in buildings:
    poly=transform(project,shape(f['geometry']));overlap=poly.intersection(union).area
    assert poly.area>0 and overlap<=poly.area+1e-6
    f['properties'].update(building_area_m2=poly.area,domain_overlap_area_m2=overlap,domain_overlap_fraction=min(1,overlap/poly.area),
        intersecting_domain_ids=[d['properties']['source_id'] for d,p in zip(domains,projected) if p.intersects(poly)],
        assessment='observed_domain_overlap_screen_only',damage_status='not_assessed',model_score=None)
assert len(buildings)==1317
(out/'building_candidates.geojson').write_text(json.dumps({'type':'FeatureCollection','features':buildings}),encoding='utf-8')
(out/'reference_domains.geojson').write_text(json.dumps({'type':'FeatureCollection','features':domains}),encoding='utf-8')
report={'building_records':len(buildings),'positive_area_overlap_records':sum(f['properties']['domain_overlap_area_m2']>0 for f in buildings),
    'over_half_footprint_overlap_records':sum(f['properties']['domain_overlap_fraction']>.5 for f in buildings),
    'building_source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'domain_source_sha256':hashlib.sha256(domainfile.read_bytes()).hexdigest(),
    'area_crs':'EPSG:32750','hazard_reference':'Ian Watkinson (2019), https://doi.org/10.17637/rh.9205184.v1, CC BY 4.0',
    'infrastructure_source':'NITCON local xBD pre-event footprint assets; preserve original xBD data terms',
    'limitations':['No Hokkaido model is applied to Palu. This is a separate observed-domain exposure demonstration.',
        'Records are not certified unique physical buildings; clipped or partly overlapping records remain possible.',
        'Domain boundaries describe morphology, not exhaustive failure labels or structural damage.',
        'Footprint/domain registration accuracy is unverified. Small boundary intersections need manual review.']}
(out/'audit.json').write_text(json.dumps(report,indent=2))
fig,axes=plt.subplots(1,2,figsize=(12,6),layout='constrained')
for ax,bounds,title in zip(axes,[(119.899,119.927,-.948,-.932),(119.888,119.928,-.994,-.967)],['Northern mapped domains','Southern mapped domains']):
    for f in domains:
        geom=shape(f['geometry'])
        for poly in ([geom] if geom.geom_type=='Polygon' else geom.geoms):
            x,y=poly.exterior.xy;ax.fill(x,y,facecolor='#e6b4a8',edgecolor='#925947',linewidth=.5,alpha=.55)
    polys=[f['geometry']['coordinates'][0] for f in buildings]
    ax.add_collection(PolyCollection(polys,facecolor='#163d57',edgecolor='none'))
    ax.set(xlim=bounds[:2],ylim=bounds[2:],title=title,xlabel='Longitude (°E)',ylabel='Latitude (°N)');ax.set_aspect('equal')
    ax.ticklabel_format(useOffset=False);ax.tick_params(axis='x',rotation=25)
fig.suptitle('Palu 2018 | 1,317 building records intersect mapped landslide domains\nObserved overlap screening only; no structural damage prediction',fontsize=12)
axes[0].legend(handles=[Patch(color='#163d57',label='Intersecting pre-event building records'),Patch(color='#e6b4a8',label='Watkinson landslide domains')],fontsize=8,loc='lower left')
fig.savefig('reports/palu_building_screening.png',dpi=180);plt.close(fig)
print(json.dumps(report,indent=2))
