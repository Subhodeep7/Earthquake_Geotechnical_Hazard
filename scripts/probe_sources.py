"""Small public metadata requests only; persist responses for reproducible discovery."""
import json
from pathlib import Path
import requests

out = Path('data/catalogs')
out.mkdir(parents=True, exist_ok=True)
queries = {
    'palu_inventory_metadata': ('https://data.usgs.gov/datacatalog/metadata/USGS.61f196a1d34e8b818add4fdf.xml', {}),
    'aria_palu': ('https://cmr.earthdata.nasa.gov/search/granules.json', {
        'short_name': 'ARIA_S1_GUNW', 'bounding_box': '119.5,-1.5,120.5,0.5',
        'temporal': '2018-09-01T00:00:00Z,2018-10-31T23:59:59Z', 'page_size': 100}),
}
# Only the two relevant data APIs are probed; alternative repositories need resolved DOI URLs.
for name in ('palu_inventory_metadata', 'aria_palu'):
    url, params = queries[name]
    try:
        r = requests.get(url, params=params, timeout=35)
        info = {'url': r.url, 'status': r.status_code, 'bytes': len(r.content)}
        if r.ok:
            (out / (name + ('.json' if name.startswith('aria') else '.xml'))).write_bytes(r.content)
        print(json.dumps(info))
    except requests.RequestException as exc:
        info = {'url': url, 'error': str(exc)}
        print(json.dumps(info))
    (out / (name + '_request.json')).write_text(json.dumps(info, indent=2), encoding='utf-8')
