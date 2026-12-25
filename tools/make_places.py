"""Search index and map names from OpenStreetMap (ODbL). Usage: make_places.py CACHE_DIR OUT_DIR
places.json rows: [name, town, easting, northing, tier, kind]. Tier 0 city, 1 borough, 2 community, 3 public place, 4 street.
Kind (public places only): p park, s school, l library or community place, h hospital, a arts and history, w worship, f fire station, m market.
Towns come from OpenStreetMap's own municipal boundaries, so every place is filed under the city, borough or township it is really in."""
import geopandas as gpd,json,sys,os,shapely,shapely.ops,numpy as np
c,out=sys.argv[1:3]
cn=gpd.read_file(f'{c}/counties.geojson').to_crs(26918); area=cn.union_all().buffer(150)
P=gpd.read_parquet(f'{c}/osm_points.parquet'); L=gpd.read_parquet(f'{c}/osm_lines.parquet'); A=gpd.read_parquet(f'{c}/osm_areas.parquet')
rows=[]
f=f'{out}/../tools/towns.parquet'
if not os.path.exists(f): gpd.read_file(f'{c}/pa.osm.pbf',layer='multipolygons',bbox=(-76.0,40.4,-74.95,41.0),where="boundary='administrative' and admin_level='8'",columns=['name','other_tags']).to_crs(26918).to_parquet(f)
M=gpd.read_parquet(f); M=M[M.name.notna()&M.representative_point().within(area)].copy()
M['kind']=[('city' if '"border_type"=>"city"' in (o or '') else 'township' if '"border_type"=>"township"' in (o or '') or 'Township' in n else 'borough') for n,o in zip(M.name,M.other_tags)]
bare=lambda n:n.replace(' Township','').replace('City of ','').replace('Borough of ','').strip()
label={i:(bare(n)+' Township' if k=='township' else bare(n)) for i,n,k in zip(M.index,M.name,M.kind)}; TR=shapely.STRtree(M.geometry.values)
def near(x,y):
    p=shapely.Point(x,y); j=TR.query(p,predicate='within'); j=j if len(j) else [TR.nearest(p)]; return label[M.index[j[0]]]
real={bare(n) for n,k in zip(M.name,M.kind) if k!='township'}
pl=P[P.place.isin(['city','town','borough','village','hamlet','suburb','neighbourhood'])&P.name.notna()&P.within(area)]
for n,k,g in zip(pl.name,pl.place,pl.geometry): rows.append([n,'',round(g.x),round(g.y),0 if n in('Allentown','Bethlehem','Easton') else 1 if n in real and bare(near(g.x,g.y))==n else 2])
for i,k,g in zip(M.index,M.kind,M.geometry):
    q=g.representative_point()
    old=[r for r in rows if r[0]==label[i] and g.contains(shapely.Point(r[2],r[3]))]
    if old: old[0][4]=min(old[0][4],1)
    else: rows.append([label[i],'',round(q.x),round(q.y),1])
seen=set()
KIND={'school':'s','college':'s','university':'s','library':'l','community_centre':'l','townhall':'l','hospital':'h','theatre':'a','arts_centre':'a','place_of_worship':'w','fire_station':'f','marketplace':'m'}
txt=lambda v:v if isinstance(v,str) else ''
def kind(r):
    k=KIND.get(txt(getattr(r,'amenity','')))
    if k: return k
    if txt(getattr(r,'leisure','')) in ('park','nature_reserve','garden'): return 'p'
    return 'a'
def pub(d):
    for r in d.itertuples():
        g=r.geometry.representative_point(); k=(r.name,round(g.x/400),round(g.y/400))
        if k in seen or not area.contains(g): continue
        seen.add(k); rows.append([r.name,near(g.x,g.y),round(g.x),round(g.y),3,kind(r)])
AM=['school','college','university','library','hospital','community_centre','theatre','arts_centre','townhall','place_of_worship','fire_station','marketplace']
def col(d,k): return d[k] if k in d else gpd.pd.Series(None,index=d.index)
for d in (A,P):
    d=d[d.name.notna()]; pub(d[col(d,'leisure').isin(['park','nature_reserve','stadium','garden'])|col(d,'amenity').isin(AM)|col(d,'tourism').isin(['museum','attraction','zoo','theme_park'])|(col(d,'aeroway')=='aerodrome')|col(d,'historic').notna()|((col(d,'landuse')=='retail')&d.name.str.contains('Mall|Promenade|Outlet|Shops|Center',na=False))|d.name.fillna('').str.fullmatch('Lehigh Valley Mall|Whitehall Mall|Palmer Park Mall|Westgate Mall')])
R=L[L.highway.notna()&L.name.notna()&~L.highway.isin(['proposed','construction','service'])]; S={}
for n,g in zip(R.name,R.geometry):
    m=g.interpolate(.5,normalized=True)
    if area.contains(m) and n.lower() not in('private','private drive'): S.setdefault((n,near(m.x,m.y)),[]).append((g.length,m.x,m.y))
for (n,t),v in S.items():
    a=np.array(v); cx,cy=np.average(a[:,1:],axis=0,weights=a[:,0]); i=np.argmin(np.hypot(a[:,1]-cx,a[:,2]-cy)); rows.append([n,t,round(a[i,1]),round(a[i,2]),4])
# two towns with one name: say which county
from collections import Counter as Ct
ct=gpd.read_file(f'{c}/counties.geojson').to_crs(26918); nc=[q for q in ct.columns if ct[q].astype(str).str.contains('Northampton').any()][0]; dup=Ct(r[0] for r in rows if r[4]<=1)
for r in rows:
    if r[4]<=1 and dup[r[0]]>1:
        h=ct[ct.contains(shapely.Point(r[2],r[3]))]
        if len(h): r[1]=str(h.iloc[0][nc]).replace(' County','')+' County'
# numbered routes, each placed where it passes closest to the middle of the valley
import re
W=gpd.read_parquet(f'{c}/osm_lines.parquet',columns=['ref','highway','geometry']); W=W[W.ref.notna()&W.highway.isin(['motorway','trunk','primary','secondary','tertiary'])&shapely.intersects(area,W.geometry.values)]; mid=shapely.Point(464000,4497000); best={}
for ref,g in zip(W.ref,W.geometry):
    for q in ref.split(';'):
        m=re.fullmatch(r'(I|US|PA) (\d{1,3})',q.strip())
        if not m: continue
        n=('Interstate ' if m[1]=='I' else 'Route ')+m[2]; p=shapely.ops.nearest_points(g.intersection(area),mid)[0]; d=p.distance(mid)
        if n not in best or d<best[n][0]: best[n]=(d,p)
rows+=[[n,near(p.x,p.y),round(p.x),round(p.y),3,'r'] for n,(d,p) in best.items()]
# the ballpark is mapped as an unnamed field; its named lawn and play area identify it
if not any(r[0]=='Coca-Cola Park' for r in rows): rows.append(['Coca-Cola Park',near(461716,4497319),461716,4497319,3,'p'])
# names people here use that the map data files under something else (Cedar Creek Parkway, and the pool inside it)
for n,x,y in [('Cedar Beach Park',456600,4493650),('Cedar Beach Pool',456694,4493795)]:
    if not any(r[0]==n for r in rows): rows.append([n,near(x,y),x,y,3,'p'])
rows.sort(key=lambda r:(r[4],r[0])); open(f'{out}/places.json','w').write(json.dumps(rows,ensure_ascii=False,separators=(',',':'))); print(len(rows),'places',{k:sum(r[4]==k for r in rows) for k in range(5)})
from collections import Counter; print(Counter(r[5] for r in rows if r[4]==3)); print([r for r in rows if r[0]=='Hamilton Street'][:3])
