"""Read only road members from a dated public ZIP using HTTP byte ranges."""
import sys,io,json,zipfile,hashlib,datetime
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import requests,shapefile
from shapely.geometry import shape,box,mapping

URL='https://download.geofabrik.de/asia/japan/hokkaido/hokkaido-180101-free.shp.zip'
OUT=Path('data/raw/hokkaido_roads_20180101');OUT.mkdir(parents=True,exist_ok=True)
class RangeReader(io.RawIOBase):
    def __init__(self,url):
        self.url=url;self.pos=0;self.transferred=0;self.session=requests.Session();self.etag=None
        with self.session.get(url,headers={'Range':'bytes=0-0'},stream=True,timeout=60) as r:
            r.raise_for_status();assert r.status_code==206,'Server must support range requests'
            self.size=int(r.headers['Content-Range'].split('/')[-1]);self.etag=r.headers.get('ETag')
        self.responses=[]
    def seekable(self):return True
    def readable(self):return True
    def tell(self):return self.pos
    def seek(self,offset,whence=0):
        self.pos=offset if whence==0 else self.pos+offset if whence==1 else self.size+offset
        if self.pos<0:raise ValueError('Negative position')
        return self.pos
    def read(self,n=-1):
        if n<0:n=self.size-self.pos
        n=min(n,self.size-self.pos)
        if n<=0:return b''
        if self.transferred+n>80_000_000:raise ValueError('Transfer cap exceeded')
        headers={'Range':f'bytes={self.pos}-{self.pos+n-1}'}
        if self.etag:headers['If-Match']=self.etag
        with self.session.get(self.url,headers=headers,stream=True,timeout=90) as r:
            r.raise_for_status();assert r.status_code==206
            assert r.headers['Content-Range'].startswith(f'bytes {self.pos}-')
            content=r.raw.read(n+1);assert len(content)==n
        self.responses.append({'offset':self.pos,'bytes':n});self.pos+=n;self.transferred+=n
        return content

def main():
    acquisition=OUT/'archive_access.json'
    if not all((OUT/('gis_osm_roads_free_1'+suffix)).exists() for suffix in ('.shp','.shx','.dbf','.prj')):
        reader=RangeReader(URL)
        with zipfile.ZipFile(reader) as z:
            members=[i for i in z.infolist() if Path(i.filename).name.startswith('gis_osm_roads_free_1.')]
            assert {Path(i.filename).suffix for i in members}>={'.shp','.shx','.dbf','.prj'}
            assert sum(i.compress_size for i in members)<70_000_000
            for i in members:
                assert i.file_size<160_000_000
                print('Reading road archive member',i.filename,i.compress_size,flush=True)
                (OUT/Path(i.filename).name).write_bytes(z.read(i))
        acquisition.write_text(json.dumps({'url':URL,'etag':reader.etag,'archive_bytes':reader.size,'transferred_bytes':reader.transferred,
            'download_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'ranges':reader.responses},indent=2))
    prj=(OUT/'gis_osm_roads_free_1.prj').read_text();assert 'WGS_1984' in prj or 'WGS 84' in prj
    bbox=box(141.825,42.57708333,142.125,42.91458334);features=[]
    r=shapefile.Reader(str(OUT/'gis_osm_roads_free_1'),encoding='utf-8')
    for record in r.iterShapeRecords(bbox=list(bbox.bounds)):
        sb=record.shape.bbox
        if sb[2]<bbox.bounds[0] or sb[0]>bbox.bounds[2] or sb[3]<bbox.bounds[1] or sb[1]>bbox.bounds[3]:continue
        geom=shape(record.shape.__geo_interface__)
        if not geom.is_valid or not geom.intersects(bbox):continue
        props=record.record.as_dict();geom=geom.intersection(bbox)
        features.append({'type':'Feature','geometry':mapping(geom),'properties':props})
    assert features
    (OUT/'roads.geojson').write_text(json.dumps({'type':'FeatureCollection','features':features}),encoding='utf-8')
    report={'source_url':URL,'archive_label_date':'2018-01-01','temporal_role':'Pre-event archive, approximately eight months before earthquake; exact database cutoff unverified',
        'feature_count':len(features),'crs':'EPSG:4326','clip_bbox':list(bbox.bounds),'attribution':'© OpenStreetMap contributors; extract by Geofabrik; clipped by this project',
        'license':'https://www.openstreetmap.org/copyright','files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.glob('gis_osm_roads_free_1.*')},
        'roads_sha256':hashlib.sha256((OUT/'roads.geojson').read_bytes()).hexdigest(),
        'limitations':['Archive date is not road construction date or completeness certification.','No road damage or passability labels.','Distinct mapped ways may be carriageways or duplicate physical corridors.']}
    (OUT/'provenance.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
