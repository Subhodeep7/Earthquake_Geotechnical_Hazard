"""Read-only audit of NITCON Palu assets; export pre-event infrastructure only."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

import shapely
from shapely import wkt
from shapely.geometry import mapping, box
import tifffile


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def footprint(path):
    with tifffile.TiffFile(path) as tif:
        page = tif.pages[0]
        tags = page.geotiff_tags or {}
        if int(tags.get('GeographicTypeGeoKey', 0)) != 4326:
            raise ValueError('Expected EPSG:4326')
        if int(tags.get('GTRasterTypeGeoKey', 0)) != 1:
            raise ValueError('Expected PixelIsArea')
        if 'ModelTransformation' in tags:
            raise ValueError('Rotated transform needs dedicated reader')
        sx, sy, _ = tags['ModelPixelScale']
        i, j, _, x, y, _ = tags['ModelTiepoint']
        if sx <= 0 or sy <= 0:
            raise ValueError('Invalid pixel scale')
        west, north = x - i * sx, y + j * sy
        return box(west, north-page.imagelength*sy,
                   west+page.imagewidth*sx, north)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    processed = args.source / 'data/processed/xbd_v1'
    raw = args.source / 'data/raw/xbd_selected_v1'
    manifest = processed / 'manifest.csv'
    rows = list(csv.DictReader(manifest.open(encoding='utf-8')))
    selected = [r for r in rows if r['pair_id'].startswith('palu-tsunami_')]
    features, tiles, records, issues = [], [], [], []
    seen = {}
    for row in selected:
        rec = dict(row)
        rec['reuse_status'] = 'excluded_source_quarantine'
        if row['status'] != 'ready':
            records.append(rec)
            continue
        try:
            paths = {k: raw / row[k] for k in
                     ('images_pre', 'images_post', 'labels_pre', 'labels_post')}
            paths['mask'] = processed / row['mask_path']
            for key, path in paths.items():
                if not path.is_file():
                    raise ValueError(f'Missing {key}: {path}')
                rec[key + '_absolute'] = str(path.resolve())
                rec[key + '_sha256'] = sha256(path)
            if rec['mask_sha256'] != row['mask_sha256']:
                raise ValueError('Processed mask hash mismatch')
            pre_extent = footprint(paths['images_pre'])
            post_extent = footprint(paths['images_post'])
            if not pre_extent.intersects(post_extent):
                raise ValueError('Pre/post extents do not overlap')
            labels = json.loads(paths['labels_pre'].read_text())
            rec['pre_capture_date'] = labels['metadata']['capture_date']
            if rec['pre_capture_date'] >= '2018-09-28':
                raise ValueError('Pre-event footprint date is not pre-event')
            rec['reuse_status'] = 'infrastructure_candidate'
            rec['bbox'] = list(pre_extent.bounds)
            tiles.append({'type': 'Feature', 'geometry': mapping(pre_extent),
                          'properties': {'pair_id': row['pair_id'],
                                         'original_split': row['split']}})
            for f in labels['features']['lng_lat']:
                uid = f['properties'].get('uid')
                try:
                    geom = wkt.loads(f['wkt'])
                    if geom.is_empty or not geom.is_valid or geom.geom_type not in ('Polygon', 'MultiPolygon'):
                        raise ValueError('Invalid polygon; not repaired automatically')
                    xmin, ymin, xmax, ymax = geom.bounds
                    if not (-180 <= xmin <= xmax <= 180 and -90 <= ymin <= ymax <= 90):
                        raise ValueError('Coordinates outside longitude/latitude range')
                    if not pre_extent.buffer(1e-5).covers(geom):
                        raise ValueError('Footprint outside source tile')
                    key = hashlib.sha256(shapely.normalize(geom).wkb).hexdigest()
                    provenance = {'pair_id': row['pair_id'], 'uid': uid,
                                  'original_split': row['split'],
                                  'capture_date': rec['pre_capture_date']}
                    if key in seen:
                        features[seen[key]]['properties']['sources'].append(provenance)
                    else:
                        seen[key] = len(features)
                        features.append({'type': 'Feature', 'geometry': mapping(geom),
                                         'properties': {'geometry_sha256': key,
                                                        'role': 'infrastructure_exposure_only',
                                                        'sources': [provenance]}})
                except (ValueError, shapely.errors.GEOSException) as exc:
                    issues.append({'pair_id': row['pair_id'], 'uid': uid, 'reason': str(exc)})
        except (ValueError, OSError, KeyError) as exc:
            rec['reuse_status'] = 'failed_audit'
            rec['audit_error'] = str(exc)
        records.append(rec)
    report = {'manifest_sha256': sha256(manifest),
              'source': str(args.source.resolve()),
              'pairs_total': len(selected),
              'pair_status': dict(Counter(r['reuse_status'] for r in records)),
              'unique_pre_event_buildings': len(features),
              'rejected_building_records': len(issues),
              'exact_geometry_duplicates_merged': sum(len(f['properties']['sources'])-1 for f in features),
              'limitations': ['Building footprints are not ground-failure labels.',
                             'No image pixel alignment or cloud audit performed.',
                             'Partial overlapping/clipped footprints are not dissolved.',
                             'Original split retained as provenance; new spatial split required.',
                             'No imagery copied; absolute source paths must remain available.',
                             'Full geographic overlap with hazard inventory is not yet verified.']}
    for name, content in [('audit.json', report), ('source_records.json', records),
                          ('rejected_buildings.json', issues),
                          ('buildings_pre.geojson', {'type': 'FeatureCollection', 'features': features}),
                          ('tiles.geojson', {'type': 'FeatureCollection', 'features': tiles})]:
        (args.out / name).write_text(json.dumps(content, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
