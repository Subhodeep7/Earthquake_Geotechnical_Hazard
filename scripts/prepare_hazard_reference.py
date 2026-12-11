"""Convert reference KMZ without silently repairing or simplifying polygons."""
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from shapely.geometry import Polygon, MultiPolygon, shape, mapping
from shapely.ops import unary_union

ns = {'k': 'http://www.opengis.net/kml/2.2'}
out = Path('data/processed/watkinson_2019_v1')
out.mkdir(parents=True, exist_ok=False)
with zipfile.ZipFile('data/raw/watkinson_2019/Landslide_domains.kmz') as z:
    root = ET.fromstring(z.read('doc.kml'))

def coordinates(element):
    return [tuple(map(float, token.split(',')[:2])) for token in element.text.split()]

features, rejected = [], []
for pm in root.findall('.//k:Placemark', ns):
    polygons = []
    for p in pm.findall('.//k:Polygon', ns):
        exterior = coordinates(p.find('k:outerBoundaryIs/k:LinearRing/k:coordinates', ns))
        holes = [coordinates(h) for h in p.findall('k:innerBoundaryIs/k:LinearRing/k:coordinates', ns)]
        polygons.append(Polygon(exterior, holes))
    geom = polygons[0] if len(polygons) == 1 else MultiPolygon(polygons)
    description = pm.findtext('k:description', '', ns)
    domain = re.search(r'<td>Domain_nam</td>\s*<td>(.*?)</td>', description, re.S)
    props = {'source_id': pm.get('id'), 'domain': domain.group(1) if domain else None,
             'source_doi': '10.17637/rh.9205184', 'role': 'positive_reference_only'}
    if geom.is_empty or not geom.is_valid:
        rejected.append(props)
        continue
    features.append({'type': 'Feature', 'properties': props, 'geometry': mapping(geom)})
(out/'landslide_domains.geojson').write_text(json.dumps({'type':'FeatureCollection','features':features}),encoding='utf-8')
union = unary_union([shape(f['geometry']) for f in features])
buildings = json.loads(Path('data/processed/nitcon_palu_v1/buildings_pre.geojson').read_text())['features']
tiles = json.loads(Path('data/processed/nitcon_palu_v1/tiles.geojson').read_text())['features']
matches = [f for f in buildings if union.intersects(shape(f['geometry']))]
(out/'buildings_intersecting_domains.geojson').write_text(json.dumps({'type':'FeatureCollection','features':matches}),encoding='utf-8')
report = {'domains_valid':len(features),'domains_rejected':rejected,
          'bounds_lonlat':list(union.bounds),
          'nitcon_tiles_intersecting':sum(union.intersects(shape(t['geometry'])) for t in tiles),
          'nitcon_building_records_intersecting':len(matches),
          'interpretation':'Geometric overlap only. Not a damage count; clipped duplicates may remain.',
          'training_ready':False,
          'reason':'Mapped domains are not independent landslide events. Survey coverage and defensible negative samples are missing.'}
(out/'audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
