"""Attach frozen cell scores to pre-event road intersections; no damage inference."""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import numpy as np
from shapely.geometry import shape,mapping,GeometryCollection
from shapely.ops import transform,unary_union
from shapely.strtree import STRtree
from pyproj import Transformer
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection,PolyCollection

def lines(g):
    if g.geom_type=='LineString':return [np.array(g.coords)]
    if hasattr(g,'geoms'):return [a for child in g.geoms for a in lines(child)]
    return []

def main():
    raw=Path('data/raw/hokkaido_roads_20180101');src=json.loads((raw/'provenance.json').read_text())
    roads=json.loads((raw/'roads.geojson').read_text())['features'];cells=json.loads(Path('outputs/gis/cell_scores.geojson').read_text())['features']
    lockfile=Path('outputs/hokkaido_experiment_v1/selection_lock.json');lock=json.loads(lockfile.read_text());threshold=lock['comparisons'][lock['selected']]['threshold']
    project=Transformer.from_crs(4326,32654,always_xy=True).transform;reverse=Transformer.from_crs(32654,4326,always_xy=True).transform
    polys=[transform(project,shape(f['geometry'])) for f in cells];tree=STRtree(polys)
    segments=[];summary=[];total_length=0
    for ri,road in enumerate(roads):
        geom=transform(project,shape(road['geometry']));full=geom.length;total_length+=full;covered=GeometryCollection();parts=[]
        for i in sorted(tree.query(geom,predicate='intersects')):
            piece=geom.intersection(polys[i]).difference(covered)
            if piece.length<.01:continue
            covered=unary_union([covered,piece]);cell=cells[i]['properties'];fraction=piece.length/full
            props={'road_record_id':ri,'osm_id':str(road['properties'].get('osm_id','')),'road_class':road['properties'].get('fclass'),
                   'name':road['properties'].get('name'),'mesh_id':cell['mesh_id'],'node_id':cell['node_id'],
                   'length_m':piece.length,'fraction_of_clipped_road':fraction,'split':cell['split'],
                   'prediction_role':cell['prediction_role'],'selected_score':cell['selected_score'],
                   'gcn_insar_score':cell['gcn_insar_score'],'inspection_candidate':bool(cell['selected_score']>=threshold),
                   'road_archive_date':'2018-01-01','damage_status':'not_assessed'}
            feature={'type':'Feature','geometry':mapping(transform(reverse,piece)),'properties':props};segments.append(feature);parts.append(props)
        covered_length=sum(p['length_m'] for p in parts);assert covered_length<=full+1e-5
        road['properties'].update(road_record_id=ri,archive_date='2018-01-01',clipped_length_m=full,
            scored_length_m=covered_length,unscored_length_m=max(0,full-covered_length),scored_fraction=covered_length/full if full else 0,
            score_status='See split-specific segment layer; unscored portions are unknown')
        summary.append(road)
    out=Path('outputs/hokkaido_road_exposure_v1');out.mkdir(parents=True,exist_ok=True)
    test=[f for f in segments if f['properties']['split']=='test']
    candidates=[f for f in test if f['properties']['inspection_candidate']]
    for name,features in [('roads_20180101.geojson',summary),('scored_segments_all_partitions.geojson',segments),('heldout_scored_segments.geojson',test),('heldout_inspection_candidates.geojson',candidates)]:
        (out/name).write_text(json.dumps({'type':'FeatureCollection','features':features}),encoding='utf-8')
    lengths={s:sum(f['properties']['length_m'] for f in segments if f['properties']['split']==s)/1000 for s in ('train','validation','test')}
    high=sum(f['properties']['length_m'] for f in test if f['properties']['inspection_candidate'])/1000
    audit={'road_archive_date':'2018-01-01','archive_source':src['source_url'],'road_records':len(roads),
        'road_geometry_length_km_in_bbox':total_length/1000,'scored_length_km_by_partition':lengths,
        'unscored_road_geometry_length_km':total_length/1000-sum(lengths.values()),'heldout_segment_records':len(test),
        'heldout_inspection_candidate_length_km':high,'heldout_inspection_candidate_segments':len(candidates),
        'heldout_length_km_by_road_class':{c:sum(f['properties']['length_m'] for f in test if f['properties']['road_class']==c)/1000 for c in sorted(set(f['properties']['road_class'] for f in test))},
        'threshold_from_validation':threshold,'selected_model':lock['selected'],
        'source_roads_sha256':src['roads_sha256'],'selection_lock_sha256':hashlib.sha256(lockfile.read_bytes()).hexdigest(),
        'original_model_retrained':False,'scope':'Exposure demonstration using mapped road/cell intersections; no infrastructure labels or road-conditioned GNN training',
        'attribution':'© OpenStreetMap contributors, ODbL 1.0; extract by Geofabrik; clipped and intersected by this project',
        'limitations':['January archive predates earthquake by about eight months; exact source cutoff and completeness unverified.',
            'Lengths count mapped way geometry, not certified unique physical road corridors.',
            'Roads in buffer gaps and excluded cells have unknown scores, not zero hazard.',
            'Candidate length is an inspection-screening output, not damaged-road length or passability.',
            'Training and validation exposure must not be represented as held-out evaluation.']}
    (out/'audit.json').write_text(json.dumps(audit,indent=2))
    fig,axes=plt.subplots(1,2,figsize=(12,7),layout='constrained')
    base_lines=[a for f in roads for a in lines(shape(f['geometry']))]
    for ax in axes:
        ax.add_collection(LineCollection(base_lines,colors='#b6b6b6',linewidths=.5))
        ax.set(xlim=(141.82,142.13),ylim=(42.575,42.925),xlabel='Longitude (°E)',ylabel='Latitude (°N)');ax.set_aspect(1/np.cos(np.deg2rad(42.75)))
        ax.ticklabel_format(useOffset=False);ax.tick_params(axis='x',rotation=25)
    testpolys=[np.array(f['geometry']['coordinates'][0]) for f in cells if f['properties']['split']=='test']
    axes[0].add_collection(PolyCollection(testpolys,facecolors='#597fa322',edgecolors='#597fa3',linewidths=.2))
    axes[0].set_title('January 2018 roads and held-out cells')
    coordinates=[];scores=[]
    for f in test:
        parts=lines(shape(f['geometry']));coordinates.extend(parts);scores.extend([f['properties']['selected_score']]*len(parts))
    lc=LineCollection(coordinates,array=np.array(scores),cmap='magma',clim=(0,1),linewidths=1.6);axes[1].add_collection(lc)
    axes[1].set_title('Held-out road segments: terrain-cell score');fig.colorbar(lc,ax=axes[1],shrink=.65,label='Uncalibrated ground-failure score')
    fig.suptitle('Hokkaido infrastructure exposure demonstration\nGrey roads have no held-out score; colours do not indicate observed road damage.',fontsize=12)
    fig.get_layout_engine().set(rect=(0,.04,1,.96))
    fig.text(.5,.01,'© OpenStreetMap contributors / Geofabrik (2018-01-01 archive); project-derived score intersections',ha='center',fontsize=8)
    fig.savefig('reports/hokkaido_road_exposure.png',dpi=180);plt.close(fig)
    print(json.dumps(audit,indent=2))

if __name__=='__main__':main()
