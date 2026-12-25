"""Full-detail ground photo for every square where people live: USDA NAIP 2022, public domain, 0.6 m per pixel.
   python tools/make_photo.py CACHE_DIR site [E N]      with E N, only the 2.4 km block around that point (a quick trial)
Writes site/photo/X_Y.webp (600 m squares, X = east/600, Y = north/600) and site/photo/index.json. Safe to stop and rerun."""
import sys,os,io,json,time,collections,concurrent.futures as cf,numpy as np,geopandas as gpd,shapely,requests
from PIL import Image
c,out=sys.argv[1],sys.argv[2]+'/photo'; os.makedirs(out,exist_ok=True); Q=600; PX=1000; K=4
S='https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer/exportImage'
B=gpd.read_parquet(f'{c}/buildings_all.parquet',columns=['geometry']).geometry.representative_point(); ct=gpd.read_file(f'{c}/counties.geojson').to_crs(26918).union_all(); shapely.prepare(ct); ok=shapely.contains_xy(ct,B.x,B.y)
n=collections.Counter(zip((B.x[ok]//Q).astype(int).tolist(),(B.y[ok]//Q).astype(int).tolist())); want={q for q,v in n.items() if v>=5}
if len(sys.argv)>4: e,m=float(sys.argv[3])//Q//K,float(sys.argv[4])//Q//K; run={q for q in want if q[0]//K==e and q[1]//K==m}
else: run=want
f=lambda q:f'{out}/{q[0]}_{q[1]}.webp'; blocks=collections.defaultdict(list)
for q in run:
    if not os.path.exists(f(q)): blocks[q[0]//K,q[1]//K].append(q)
def get(j):
    (bx,by),L=j; s=Q*K; x,y=bx*s,by*s; err=''
    for a in range(5):
        try:
            r=requests.get(S,params=dict(bbox=f'{x},{y},{x+s},{y+s}',bboxSR=26918,imageSR=26918,size=f'{PX*K},{PX*K}',format='jpg',compressionQuality=92,interpolation='RSP_BilinearInterpolation',f='image'),headers={'User-Agent':'lehigh-valley-3d'},timeout=150)
            if r.ok and r.content[:2]==b'\xff\xd8':
                im=Image.open(io.BytesIO(r.content)).convert('RGB')
                for q in L:
                    i,k=q[0]-bx*K,K-1-(q[1]-by*K); t=im.crop((i*PX,k*PX,(i+1)*PX,(k+1)*PX)); t.save(f(q)+'.part','WEBP',quality=66,method=4); os.rename(f(q)+'.part',f(q))
                return 0
            err=r.status_code
        except Exception as e: err=type(e).__name__
        time.sleep(3*(a+1))
    print('FAIL',bx,by,err,flush=True); return 1
t=time.time(); bad=0; print(len(run),'squares,',len(blocks),'downloads',flush=True)
with cf.ThreadPoolExecutor(6) as ex:
    for i,b in enumerate(ex.map(get,blocks.items())):
        bad+=b
        if i%25==24: print(i+1,'done',round(time.time()-t),'s',flush=True)
have=sorted(q for q in want if os.path.exists(f(q))); g=collections.defaultdict(list)
for x,y in have: g[x].append(y)
json.dump(g,open(f'{out}/index.json','w'),separators=(',',':'))
print(len(have),'of',len(want),'squares ready,',bad,'failed,',round(sum(os.path.getsize(f(q)) for q in have)/1e6,1),'MB,',round(time.time()-t),'s')
