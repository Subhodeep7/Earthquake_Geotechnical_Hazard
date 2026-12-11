"""Independent artifact consistency checks and spatial coverage figure."""
import csv
import hashlib
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from shapely.geometry import shape
from shapely.ops import unary_union

out=Path('reports');out.mkdir(exist_ok=True)
base=Path('data/processed')
buildings=json.loads((base/'nitcon_palu_v1/buildings_pre.geojson').read_text())['features']
tiles=json.loads((base/'nitcon_palu_v1/tiles.geojson').read_text())['features']
domains=json.loads((base/'watkinson_2019_v1/landslide_domains.geojson').read_text())['features']
audit=json.loads((base/'nitcon_palu_v1/audit.json').read_text())
sar=list(csv.DictReader((base/'sar_palu_v1/observations.csv').open()))
assert len(buildings)==audit['unique_pre_event_buildings']
assert len(tiles)==audit['pair_status']['infrastructure_candidate']
assert all(shape(f['geometry']).is_valid and not shape(f['geometry']).is_empty for f in buildings+domains+tiles)
assert len({f['properties']['geometry_sha256'] for f in buildings})==len(buildings)
assert all('damage' not in f['properties'] for f in buildings)
union=unary_union([shape(f['geometry']) for f in domains])
overlap=sum(union.intersects(shape(f['geometry'])) for f in buildings)
expected=json.loads((base/'watkinson_2019_v1/audit.json').read_text())
assert overlap==expected['nitcon_building_records_intersecting']
assert len(sar)==json.loads((base/'sar_palu_v1/audit.json').read_text())['accepted_observations']
for root in ('watkinson_2019','broerse_2022','dans_palu'):
    raw=Path('data/raw')/root
    for f in json.loads((raw/'provenance.json').read_text())['files']:
        assert hashlib.sha256((raw/f['name']).read_bytes()).hexdigest()==f['sha256']
checks={'status':'passed','checks':['Geometry validity and nonempty exports',
    'Unique exact building geometry hashes','Artifact counts match audit reports',
    'Independent infrastructure/domain intersection recount','Downloaded source SHA-256 verification'],
    'not_verified':['Image pixel alignment','Regional label completeness','Radar sign conventions',
                    'Building identity across clipped tiles','Model performance']}
(out/'validation.json').write_text(json.dumps(checks,indent=2))
wide=json.loads((base/'dans_palu_v1/Coseismic_C.geojson').read_text())['features']
survey=json.loads((base/'dans_palu_v1/study_area.geojson').read_text())['features']
assert len(wide)==706 and all(shape(f['geometry']).is_valid for f in wide+survey)
fig,axes=plt.subplots(1,3,figsize=(17,6),layout='constrained')
for ax in axes:
    for tile in tiles:
        x,y=shape(tile['geometry']).exterior.xy
        ax.plot(x,y,color='#8e9ba7',linewidth=.5,alpha=.8)
    for feature in domains:
        g=shape(feature['geometry'])
        for p in ([g] if g.geom_type=='Polygon' else g.geoms):
            x,y=p.exterior.xy;ax.fill(x,y,color='#d04b32',alpha=.55)
    points=[r for r in sar if r['method']=='InSAR']
    ax.scatter([float(r['longitude']) for r in points],[float(r['latitude']) for r in points],
               s=9,color='#136b9b',label='Reduced InSAR observation centers',zorder=3)
    ax.set_xlabel('Longitude (degrees east)');ax.set_ylabel('Latitude (degrees north)')
    ax.set_aspect('equal');ax.grid(alpha=.15)
axes[0].set(xlim=(119.77,120.03),ylim=(-1.08,-.73),title='Palu: infrastructure and radar coverage')
axes[1].set(xlim=(119.88,119.94),ylim=(-1.005,-.92),title='Published landslide domains: local detail')
for f in wide:
    x,y=shape(f['geometry']).exterior.xy
    axes[2].fill(x,y,color='#d04b32',alpha=.9)
for f in survey:
    x,y=shape(f['geometry']).exterior.xy
    axes[2].plot(x,y,color='#323232',linewidth=1.2)
axes[2].set(xlim=(119.86,120.22),ylim=(-1.55,-1.05),title='Broader DANS inventory and survey boundary')
axes[0].legend(loc='upper left',fontsize=8)
fig.suptitle('Dataset feasibility audit — not a predicted hazard map',fontsize=14)
fig.text(.5,-.025,'Grey: xBD tiles | Red: reference failure polygons (different inventories) | Blue: reduced InSAR centers | Black: DANS study boundary',ha='center',fontsize=9)
fig.savefig(out/'coverage_audit.png',dpi=170,bbox_inches='tight')
plt.close(fig)
print(json.dumps(checks,indent=2))
