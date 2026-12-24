"""Search index from OpenStreetMap (ODbL): towns, public places and streets. Usage: make_places.py CACHE_DIR OUT.json"""
import geopandas as gpd,json,sys,numpy as np
from scipy.spatial import cKDTree
c,out=sys.argv[1:3]
cn=gpd.read_file(f'{c}/counties.geojson').to_crs(26918); area=cn.union_all().buffer(150)
P=gpd.read_parquet(f'{c}/osm_points.parquet'); L=gpd.read_parquet(f'{c}/osm_lines.parquet'); A=gpd.read_parquet(f'{c}/osm_areas.parquet')
rows=[]
pl=P[P.place.isin(['city','town','borough','village','hamlet','suburb','neighbourhood'])&P.name.notna()&P.within(area)]
for n,k,g in zip(pl.name,pl.place,pl.geometry): rows.append([n,'',round(g.x),round(g.y),{'city':0,'town':1,'borough':1}.get(k,2)])
towns=pl[pl.place.isin(['city','town','borough','village'])]; T=cKDTree(np.c_[towns.geometry.x,towns.geometry.y]); tn=list(towns.name)
near=lambda x,y:tn[T.query([x,y])[1]]
seen=set()
def pub(d):
    for r in d.itertuples():
        g=r.geometry.representative_point(); k=(r.name,round(g.x/400),round(g.y/400))
        if k in seen or not area.contains(g): continue
        seen.add(k); rows.append([r.name,near(g.x,g.y),round(g.x),round(g.y),3])
AM=['school','college','university','library','hospital','community_centre','theatre','arts_centre','townhall','place_of_worship','fire_station','marketplace']
def col(d,k): return d[k] if k in d else gpd.pd.Series(None,index=d.index)
for d in (A,P):
    d=d[d.name.notna()]; pub(d[col(d,'leisure').isin(['park','nature_reserve','stadium','garden'])|col(d,'amenity').isin(AM)|col(d,'tourism').isin(['museum','attraction','zoo','theme_park'])|col(d,'historic').notna()])
R=L[L.highway.notna()&L.name.notna()&~L.highway.isin(['proposed','construction','service'])]; S={}
for n,g in zip(R.name,R.geometry):
    m=g.interpolate(.5,normalized=True)
    if area.contains(m): S.setdefault((n,near(m.x,m.y)),[]).append((g.length,m.x,m.y))
for (n,t),v in S.items():
    a=np.array(v); cx,cy=np.average(a[:,1:],axis=0,weights=a[:,0]); i=np.argmin(np.hypot(a[:,1]-cx,a[:,2]-cy)); rows.append([n,t,round(a[i,1]),round(a[i,2]),4])
rows.sort(key=lambda r:(r[4],r[0])); open(out,'w').write(json.dumps(rows,ensure_ascii=False,separators=(',',':'))); print(len(rows),'places',{k:sum(r[4]==k for r in rows) for k in range(5)}); print(rows[:4],[r for r in rows if r[0]=='Hamilton Street'][:3])
