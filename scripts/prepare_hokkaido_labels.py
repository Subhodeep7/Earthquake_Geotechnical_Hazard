"""Join official failure types by mesh ID; no target attributes become features."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import io,json,zipfile
import shapefile
from pyproj import CRS,Transformer
from shapely.geometry import shape,mapping
from shapely.ops import transform,unary_union

out=Path('data/processed/hokkaido_labels_v1');out.mkdir(parents=True,exist_ok=False)
collections={};counts={}
for kind in ('houkai','jisuberi'):
    path=Path(f'data/raw/hokkaido_gsi/Iburi2018_{kind}.zip')
    with zipfile.ZipFile(path) as z:
        files={ext:io.BytesIO(z.read(next(n for n in z.namelist() if n.endswith('.'+ext)))) for ext in ('shp','shx','dbf')}
        crs=CRS.from_wkt(z.read(next(n for n in z.namelist() if n.endswith('.prj'))).decode())
        assert crs.to_epsg()==4612
        projector=Transformer.from_crs(crs,4326,always_xy=True).transform
        reader=shapefile.Reader(**files,encoding='cp932')
        data={}
        for sr in reader.iterShapeRecords():
            p=sr.record.as_dict();key=p['KEY_CODE'];geom=shape(sr.shape.__geo_interface__)
            assert geom.is_valid and not geom.is_empty
            assert key not in data and p['existence'] in (0,1)
            data[key]=(transform(projector,geom),p)
        collections[kind]=data;counts[kind]={'records':len(data),'positive':sum(p['existence'] for g,p in data.values())}
a,b=collections['houkai'],collections['jisuberi']
assert set(a)==set(b)
features=[]
for key in sorted(a):
    ga,pa=a[key];gb,pb=b[key]
    assert ga.hausdorff_distance(gb)<1e-7
    assert pa['LiDAR']==pb['LiDAR']
    props={'mesh_id':key,'label':int(pa['existence'] or pb['existence']),
           'slope_failure':pa['existence'],'landslide':pb['existence'],
           'water_percent':pa['waterps'],'label_lidar':pa['LiDAR']}
    features.append({'type':'Feature','geometry':mapping(ga),'properties':props})
collection={'type':'FeatureCollection','features':features}
(out/'meshes.geojson').write_text(json.dumps(collection),encoding='utf-8')
area=unary_union([shape(f['geometry']) for f in features])
(out/'survey.geojson').write_text(json.dumps({'type':'FeatureCollection','features':[{'type':'Feature','geometry':mapping(area),'properties':{'role':'union_of_published_survey_meshes'}}]}))
report={'source_counts':counts,'meshes':len(features),'positive_union':sum(f['properties']['label'] for f in features),
        'bounds':list(area.bounds),'crs_source':'EPSG:4612 JGD2000','crs_output':'EPSG:4326',
        'target':'GSI existence of sampled ground-failure points within approximately 250 m mesh, OR of slope failure and landslide',
        'label_lidar_counts':{str(i):sum(f['properties']['label_lidar']==i for f in features) for i in (0,1)},
        'excluded_from_features':['existence','num_org','density','LiDAR','slope_failure','landslide'],
        'limitations':['Grid existence is not exact polygon intersection or individual landslide count.',
                       'Source labels combine optical and post-event LiDAR interpretation.',
                       'Unmapped false negatives and small failures remain possible.']}
(out/'audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
