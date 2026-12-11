"""Strict reader for the observed single-ring MIF inventory; retain rejects."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import csv
import json
from pyproj import Transformer
from shapely.geometry import Polygon, Point, shape, mapping
from shapely.ops import transform, unary_union
from shapely.validation import explain_validity

out=Path('data/processed/dans_palu_v1');out.mkdir(parents=True,exist_ok=False)
raw=Path('data/raw/dans_palu')
to_geo=Transformer.from_crs(32750,4326,always_xy=True).transform
to_m=Transformer.from_crs(4326,32750,always_xy=True).transform

def read_regions(stem):
    lines=(raw/(stem+'.mif')).read_text().splitlines()
    assert 'CoordSys Earth Projection 8, 104, "m", 117, 0, 0.9996, 500000, 10000000' in lines
    records=list(csv.reader((raw/(stem+'.mid')).open()))
    features,rejects=[],[]
    i=lines.index('Data')+1;record=0
    while i<len(lines):
        line=lines[i].strip();i+=1
        if not line or line.startswith(('Pen ', 'Brush ', 'Center ')):
            continue
        if line!='Region 1':
            raise ValueError(f'Unsupported geometry line: {line}')
        n=int(lines[i].strip());i+=1
        coords=[tuple(map(float,s.split())) for s in lines[i:i+n]];i+=n
        assert all(len(c)==2 for c in coords)
        assert coords[0]==coords[-1], 'Unclosed source ring'
        geom=Polygon(coords)
        props={'source_row':record,'source_attributes':records[record],
               'source_doi':'10.17026/dans-26p-urya','area_m2':geom.area}
        record+=1
        if not geom.is_valid or geom.is_empty:
            rejects.append({**props,'reason':explain_validity(geom)});continue
        features.append({'type':'Feature','properties':props,'geometry':mapping(transform(to_geo,geom))})
    assert record==len(records),'MIF/MID count mismatch'
    (out/(stem+'.geojson')).write_text(json.dumps({'type':'FeatureCollection','features':features}),encoding='utf-8')
    return features,rejects,record

landslides,rejected,total=read_regions('Coseismic_C')
survey,survey_rejected,survey_total=read_regions('study_area')
if survey_rejected:
    raise ValueError('Invalid survey boundary')
coverage=unary_union([shape(f['geometry']) for f in survey])
failures=unary_union([shape(f['geometry']) for f in landslides])
failure_m=transform(to_m,failures)
sar=list(csv.DictReader(open('data/processed/sar_palu_v1/observations.csv')))
insar=[r for r in sar if r['method']=='InSAR']
covered=[r for r in insar if coverage.covers(Point(float(r['longitude']),float(r['latitude'])))]
positive=[r for r in covered if failures.covers(Point(float(r['longitude']),float(r['latitude'])))]
report={'source_polygon_records':total,'valid_polygons':len(landslides),'quarantined':rejected,
        'survey_features':len(survey),'inventory_bbox':list(failures.bounds),
        'landslides_not_fully_inside_survey':sum(not coverage.buffer(1e-8).covers(shape(f['geometry'])) for f in landslides),
        'insar_centers_in_survey':len(covered),'insar_centers_in_landslides':len(positive),
        'insar_centers_within_1km_of_landslides':sum(Point(*to_m(float(r['longitude']),float(r['latitude']))).distance(failure_m)<=1000 for r in covered),
        'training_ready':False,
        'remaining':['Verify mapped-area and mapping-date interpretation against associated paper.',
                     'Acquire DEM and appropriate-date land cover.',
                     'Resolve dense radar/support and coherence requirements.',
                     'Define independent spatial splits and minimum evaluable failures before training.']}
(out/'audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
