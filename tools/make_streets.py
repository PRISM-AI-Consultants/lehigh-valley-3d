"""Street centrelines for the map, one small file per 4 km square, from OpenStreetMap (ODbL). Usage: make_streets.py CACHE_DIR OUT_DIR
Names on the map, the street you are walking on, and the asphalt and curbs drawn near the ground all read these files.
{n: [names], w: [[name number or -1, width, sidewalk?, big road?, x, y, dx, dy, ...]]}. Units are decimetres from the square's south-west corner."""
import geopandas as gpd,json,sys,os,shutil,numpy as np,shapely
from collections import defaultdict
c,out=sys.argv[1:3]; S=4000
area=gpd.read_file(f'{c}/counties.geojson').to_crs(26918).union_all().buffer(150); shapely.prepare(area)
L=gpd.read_parquet(f'{c}/osm_lines.parquet',columns=['name','highway','lanes','width','service','tunnel','geometry'])
LANES={'motorway':2,'trunk':2,'primary':3,'secondary':2.6,'tertiary':2.4,'residential':2.4,'unclassified':1.9,'living_street':1.8,'motorway_link':1.3,'trunk_link':1.3,'primary_link':1.3,'secondary_link':1.3,'tertiary_link':1.3,'service':1.1,'pedestrian':1.6}
BIG={'motorway','trunk','primary','secondary'}; NOWALK={'motorway','motorway_link','trunk_link','service','pedestrian'}
L=L[L.highway.isin(list(LANES))&(L.tunnel!='yes')&((L.highway!='service')|(L.service=='alley')|L.name.notna())]
L=L[shapely.intersects(area,L.geometry.values)]
def num(v):
    try: f=float(str(v).split(';')[0].split()[0]); return f if f==f else 0
    except Exception: return 0
B=gpd.read_parquet(f'{c}/buildings_all.parquet',columns=['geometry']); tree=shapely.STRtree(shapely.centroid(B.geometry.values))
near=np.bincount(tree.query(L.geometry.values,predicate='dwithin',distance=42)[0],minlength=len(L)); per=near/np.maximum(L.geometry.length.values,60)*100
# main streets have fewer, bigger buildings, but they stand right at the road
front=np.bincount(shapely.STRtree(B.geometry.values).query(L.geometry.values,predicate='dwithin',distance=18)[0],minlength=len(L))/np.maximum(L.geometry.length.values,60)*100; per=np.where(front>=1.6,np.maximum(per,2.6),per)
cells=defaultdict(lambda:([],{},[]))
for r,g,p,fr in zip(L.itertuples(),shapely.simplify(L.geometry.values,.35),per,front):
    if r.highway=='trunk' and (fr<1.6 or not isinstance(r.name,str)): p=0 # a state road is a main street only where buildings front on it
    w=num(r.width) if 2<num(r.width)<40 else (num(r.lanes)*3.4 if num(r.lanes) else LANES[r.highway]*3.4)+.8
    x0,y0,x1,y1=g.bounds; nm=r.name if isinstance(r.name,str) and r.name.lower() not in('private','private drive','driveway') else None
    for X in range(int((x0-60)//S),int((x1+60)//S)+1):
        for Y in range(int((y0-60)//S),int((y1+60)//S)+1):
            q=shapely.clip_by_rect(g,X*S-60,Y*S-60,X*S+S+60,Y*S+S+60)
            for part in shapely.get_parts(q):
                if part.geom_type!='LineString' or part.length<1: continue
                names,ix,ways=cells[X,Y]; k=-1
                if nm:
                    if nm not in ix: ix[nm]=len(names); names.append(nm)
                    k=ix[nm]
                P=np.round((shapely.get_coordinates(part)-[X*S,Y*S])*10).astype(int); D=np.vstack([P[:1],np.diff(P,axis=0)])
                ways.append([k,round(w*10),int(p>=2.6 and r.highway not in NOWALK),int(r.highway in BIG)]+D.ravel().tolist())
d=f'{out}/streets'; shutil.rmtree(d,ignore_errors=True); os.makedirs(d); tot=0
for (X,Y),(names,_,ways) in cells.items():
    s=json.dumps(dict(n=names,w=ways),ensure_ascii=False,separators=(',',':')); tot+=len(s.encode()); open(f'{d}/{X}_{Y}.json','w').write(s)
open(f'{d}/index.json','w').write(json.dumps(sorted(f'{a}_{b}' for a,b in cells),separators=(',',':')))
print(len(cells),'squares',sum(len(v[2]) for v in cells.values()),'pieces',round(tot/1e6,2),'MB; with sidewalks',round(float((per>=2.6).mean()),2))
