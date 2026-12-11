"""Acquire and audit external inventory; no external model prediction is made."""
import sys,io,json,zipfile,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import requests,shapefile
from pyproj import CRS,Transformer
from shapely.geometry import shape,mapping
from shapely.ops import transform,unary_union
raw=Path('data/raw/kumamoto_inventory');raw.mkdir(parents=True,exist_ok=True)
out=Path('data/processed/kumamoto_inventory_v1');out.mkdir(parents=True,exist_ok=True)
collections={};sources=[]
for kind in ('houkai','jisuberi'):
    url=f'https://gisstar.gsi.go.jp/research_SGDAS/Kumamoto2016_{kind}.zip';path=raw/(kind+'.zip')
    if not path.exists():
        with requests.get(url,stream=True,timeout=45) as r:
            r.raise_for_status();data=r.raw.read(5_000_001);assert len(data)<=5_000_000;path.write_bytes(data)
    sources.append({'url':url,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size})
    with zipfile.ZipFile(path) as z:
        files={e:io.BytesIO(z.read(next(n for n in z.namelist() if n.endswith('.'+e)))) for e in ('shp','shx','dbf')}
        crs=CRS.from_wkt(z.read(next(n for n in z.namelist() if n.endswith('.prj'))).decode());assert crs.to_epsg()==4612
        projector=Transformer.from_crs(crs,4326,always_xy=True).transform;records={}
        for record in shapefile.Reader(**files,encoding='cp932').iterShapeRecords():
            p=record.record.as_dict();key=str(p['KEY_CODE']);geom=shape(record.shape.__geo_interface__)
            assert key not in records and p['existence'] in (0,1) and geom.is_valid and not geom.is_empty
            records[key]=(transform(projector,geom),p)
        collections[kind]=records
a,b=collections['houkai'],collections['jisuberi'];assert set(a)==set(b)
features=[]
for key in sorted(a):
    ga,pa=a[key];gb,pb=b[key];assert ga.hausdorff_distance(gb)<1e-7
    features.append({'type':'Feature','geometry':mapping(ga),'properties':{'mesh_id':key,
        'label':int(pa['existence'] or pb['existence']),'slope_failure':pa['existence'],'landslide':pb['existence'],
        'water_percent':pa['waterps'],'source_org_slope_failure':str(pa.get('org','unspecified')),
        'source_org_landslide':str(pb.get('org','unspecified'))}})
union=unary_union([shape(f['geometry']) for f in features]);positive=sum(f['properties']['label'] for f in features)
(out/'meshes.geojson').write_text(json.dumps({'type':'FeatureCollection','features':features}),encoding='utf-8')
(out/'survey.geojson').write_text(json.dumps({'type':'FeatureCollection','features':[{'type':'Feature','geometry':mapping(union),'properties':{'role':'published_mesh_extent'}}]}))
report={'meshes':len(features),'positive_union':positive,'negative':len(features)-positive,'bounds':list(union.bounds),
    'source_counts':{k:len(v) for k,v in collections.items()},'crs_original':'EPSG:4612','crs_export':'EPSG:4326',
    'valid_geometry_and_matching_mesh_ids':True,'minimum_class_count_gate':min(positive,len(features)-positive)>=100,
    'source_organization_values':sorted(set(f['properties']['source_org_slope_failure'] for f in features)),
    'sources':sources,'inventory_page':'https://gisstar.gsi.go.jp/research_SGDAS/Inventory.html',
    'required_citations':['https://doi.org/10.57499/JOURNAL_135_06','https://doi.org/10.57499/JOURNAL_136_03','https://doi.org/10.1007/s10346-022-01909-4','https://www.bosai.go.jp/mizu/dosha.html'],
    'status':'Prepared external labels for feasibility checks only; no model inference or performance evaluation',
    'open_gates':['Radar CRS and zero-value semantics','Pair timing and label-event alignment','Radar coverage on positives','Independence of original labels from radar predictor processing']}
(out/'audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
