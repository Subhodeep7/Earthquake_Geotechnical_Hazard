"""Preserve reduced SAR observations and quantify their spatial support."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '.deps'))
import csv
import io
import json
import zipfile
import hashlib
import h5py
import numpy as np
from pyproj import Transformer
from shapely.geometry import shape, Point
from shapely.ops import unary_union, transform

out = Path('data/processed/sar_palu_v1')
if out.exists() and any(out.iterdir()):
    raise FileExistsError(f'Refusing to overwrite {out}')
out.mkdir(parents=True, exist_ok=True)
domains = json.loads(Path('data/processed/watkinson_2019_v1/landslide_domains.geojson').read_text())['features']
union = unary_union([shape(f['geometry']) for f in domains])
project = Transformer.from_crs(4326, 32750, always_xy=True).transform
union_m = transform(project, union)
rows, rejected, sources = [], [], []

def text_value(dataset):
    return dataset[:].tobytes().decode().strip('\x00 ')

with zipfile.ZipFile('data/raw/broerse_2022/SAR_displacements.zip') as z:
    for name in sorted(z.namelist()):
        if not name.endswith('.nc') or name.startswith('__MACOSX'):
            continue
        payload = z.read(name)
        with h5py.File(io.BytesIO(payload)) as f:
            units = {k: f[k].attrs.get('units', b'').decode() for k in ('lon','lat','d','inc','area')}
            if units != {'lon':'degrees east','lat':'degrees north','d':'meters','inc':'degrees','area':'meters squared'}:
                raise ValueError(f'Unexpected units: {name}: {units}')
            method, orbit = text_value(f['type']), text_value(f['orbit'])
            vectors = {k: f[k][:].reshape(-1) for k in ('lon','lat','d','inc','area')}
            n = len(vectors['lon'])
            if len(vectors['inc']) == 1:
                vectors['inc'] = np.repeat(vectors['inc'], n)
            assert all(len(v) == n for v in vectors.values())
            azimuth = float(f['az'][0])
            assert np.isfinite(azimuth)
            sources.append({'member':name, 'sha256':hashlib.sha256(payload).hexdigest(),
                            'rows':n, 'method':method, 'orbit':orbit, 'units':units})
            for i in range(n):
                lon, lat, d, inc, area = [float(vectors[k][i]) for k in ('lon','lat','d','inc','area')]
                if not (np.isfinite([lon,lat,d,inc,area]).all() and -180<=lon<=180
                        and -90<=lat<=90 and 0<=inc<=90 and area>0):
                    rejected.append({'source':name,'row':i,'reason':'nonfinite or invalid coordinate/incidence/area'})
                    continue
                x,y = project(lon,lat)
                rows.append({'source':Path(name).name,'source_row':i,'pair':int(f['pair'][0]),
                             'method':method,'orbit':orbit,'longitude':lon,'latitude':lat,
                             'displacement_m':d,'incidence_deg':inc,'azimuth_deg':azimuth,
                             'quadtree_area_m2':area,'equivalent_support_width_m':area**0.5,
                             'distance_to_reference_domains_m':Point(x,y).distance(union_m)})
with (out/'observations.csv').open('w',newline='',encoding='utf-8') as stream:
    writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
stats = {}
for method in sorted({r['method'] for r in rows}):
    rr=[r for r in rows if r['method']==method]
    stats[method]={'n':len(rr),'centers_in_domains':sum(r['distance_to_reference_domains_m']==0 for r in rr),
                   'centers_within_1km':sum(r['distance_to_reference_domains_m']<=1000 for r in rr),
                   'median_support_width_m':float(np.median([r['equivalent_support_width_m'] for r in rr]))}
report={'accepted_observations':len(rows),'rejected':rejected,'methods':stats,
        'sources':sources,'training_ready':False,
        'limitations':['Reduced quadtree observations, not full-resolution deformation rasters.',
                       'No coherence layer or quadtree polygon boundaries supplied.',
                       'SAR methods retained separately; offsets and MAI are not InSAR LOS.',
                       'Equivalent support width is sqrt(area), not actual cell geometry.',
                       'LOS sign convention and acquisition dates require paper verification.',
                       'Repository license CC BY-NC 4.0 differs from archive README CC BY-NC 2.0; preserve both.',
                       'Do not interpolate these observations into independent building-scale labels.']}
(out/'audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='sources'},indent=2))
