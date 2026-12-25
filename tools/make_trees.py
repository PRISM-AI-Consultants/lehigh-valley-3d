"""3D trees for the towns outside the three city centres, one small file per 1 km square.
MEASURED: position and top height, from vegetation returns of the 2019 USGS lidar. INFERRED: crown width and look.
Usage: make_trees.py CACHE_DIR OUT_DIR [E N radius_m]   (the optional spot is for a quick trial)
OUT/trees/X_Y.bin (X = east/1000, Y = north/1000) is gzip of n trees by column: east dm u2, north dm u2, ground dm u2, height in 0.2 m u1, crown radius in 0.05 m u1.
index.json lists the squares that exist."""
import sys,os,json,glob,gzip,time,numpy as np,concurrent.futures as cf
c,out=os.path.abspath(sys.argv[1]),os.path.abspath(sys.argv[2]);spot=[float(v) for v in sys.argv[3:6]]
sys.dont_write_bytecode=True;sys.path.insert(0,os.path.dirname(c)+'/pipeline')
if not os.path.exists(sys.path[0]+'/terrain.py'):sys.path[0]=os.path.dirname(c)+'/scripts'
import lvconfig
if os.environ.get('LV_DATA'):lvconfig.DATA=os.environ['LV_DATA'] # folder holding dem_10m_utm18n_navd88.tif from pipeline/01_dem.py
import geopandas as gpd,shapely,scipy.ndimage as nd,terrain as TR
from rasterio.features import rasterize;from rasterio.transform import from_origin;from scipy.spatial import cKDTree
DT=np.dtype([('x','<f4'),('y','<f4'),('z','<f4'),('c','u1'),('r','u1')])
CITY=[(460000,4494500,2600),(468200,4496600,3000),(482400,4504200,2600)] # these have their own tree sets
R,WIN,LOW,PAD=2.,7.,4.,40
_K={}
def pq(n,cols): # read once per worker
    if n not in _K:_K[n]=gpd.read_parquet(f'{c}/{n}.parquet',columns=cols);_K[n].sindex
    return _K[n]
def tile(f):
    _,x,y=os.path.basename(f)[:-4].split('_');x,y=int(x)*1000,int(y)*1000;bb=(x-PAD,y-PAD,x+4000+PAD,y+4000+PAD);Q=[]
    for i in(-1,0,1):
        for j in(-1,0,1):
            g=f'{c}/pts/L1_{x//1000+4*i}_{y//1000+4*j}.bin'
            if not os.path.exists(g):continue
            a=np.fromfile(g,DT);a=a[a['c']==1];E,N=a['x'].astype('f8')+x+4000*i,a['y'].astype('f8')+y+4000*j;m=(E>bb[0])&(E<bb[2])&(N>bb[1])&(N<bb[3]);Q.append(np.c_[E[m],N[m],a['z'][m]])
    P=np.concatenate(Q)
    if not len(P):return[]
    b=pq('buildings_all',['geometry']).cx[bb[0]-160:bb[2]+160,bb[1]-160:bb[3]+160]
    if len(b)<5:return[]
    L=pq('osm_lines',['highway','bridge','geometry']).cx[bb[0]:bb[2],bb[1]:bb[3]];A=pq('osm_areas',['natural','waterway','geometry']).cx[bb[0]:bb[2],bb[1]:bb[3]]
    water=A[(A.natural=='water')|(A.waterway=='riverbank')].geometry.buffer(0).buffer(-2);no=[(q,1) for q in [*b.geometry.buffer(1.),*L[L.bridge.notna()].geometry.buffer(11),*water[~water.is_empty]]]
    W=int((4000+2*PAD)/R);x0,y1=bb[0],bb[3];h=P[:,2]-TR.zbest(P[:,0],P[:,1]);i=((y1-P[:,1])/R).astype(int);j=((P[:,0]-x0)/R).astype(int);ok=(h>LOW)&(h<36)&(i>=0)&(j>=0)&(i<W)&(j<W);g=np.zeros((W,W),'f4');np.maximum.at(g,(i[ok],j[ok]),h[ok])
    if no:g[rasterize(no,(W,W),transform=from_origin(x0,y1,R,R),dtype='u1')>0]=0
    s=nd.gaussian_filter(nd.maximum_filter(g,3),.7);k=int(round(WIN/R))|1;pk=(s==nd.maximum_filter(s,k))&(s>LOW*.8);cov=nd.uniform_filter((g>LOW*.8).astype('f4'),k);a,q=np.nonzero(pk&(cov>.16))
    T=np.c_[x0+(q+.5)*R,y1-(a+.5)*R,np.maximum(nd.maximum_filter(g,k)[a,q],LOW)]
    for X,Y,r in CITY:T=T[~((abs(T[:,0]-X)<r)&(abs(T[:,1]-Y)<r))]
    if len(T)<2:return[]
    # trees people can walk up to: everything within 150 m of a building
    T=T[cKDTree(shapely.get_coordinates(b.geometry.centroid)).query(T[:,:2],distance_upper_bound=150)[0]<150]
    wd=L[L.highway.notna()&~L.highway.isin(['footway','path','steps','cycleway','track'])];wd=wd.geometry.buffer(3.5).union_all() if len(wd) else shapely.Polygon();shapely.prepare(wd);T=T[~shapely.contains_xy(wd,T[:,0],T[:,1])]
    if len(T)<2:return[]
    d=cKDTree(T[:,:2]).query(T[:,:2],2)[0][:,1];z=T[:,2];r=np.clip(np.maximum(np.minimum(d*.7,z*.42),z*.22),1.2,6.5);G=TR.zbest(T[:,0],T[:,1]);made=[]
    for X in range(x//1000,x//1000+4):
        for Y in range(y//1000,y//1000+4):
            m=(T[:,0]>=X*1000)&(T[:,0]<X*1000+1000)&(T[:,1]>=Y*1000)&(T[:,1]<Y*1000+1000);n=int(m.sum())
            if spot and np.hypot(X*1000+500-spot[0],Y*1000+500-spot[1])>spot[2]:continue
            if n<3:continue
            u=lambda v,t:np.round(v).astype(t).tobytes();o=np.flatnonzero(m);o=o[np.lexsort((T[o,0],T[o,1]//50))]
            body=u((T[o,0]-X*1000)*10,'<u2')+u((T[o,1]-Y*1000)*10,'<u2')+u(np.clip(G[o],0,6500)*10,'<u2')+u(z[o]*5,'u1')+u(r[o]*20,'u1');p=f'{out}/trees/{X}_{Y}.bin'
            open(p,'wb').write(gzip.compress(body,9,mtime=0));made.append((X,Y,n,os.path.getsize(p)))
    return made
if __name__=='__main__':
    os.makedirs(out+'/trees',exist_ok=True);t=time.time();F=sorted(glob.glob(c+'/pts/L1_*.bin'))
    if spot:F=[f for f in F if abs(int(f.split('_')[-2])*1000+2000-spot[0])<2000+spot[2] and abs(int(f.split('_')[-1][:-4])*1000+2000-spot[1])<2000+spot[2]]
    M=[]
    with cf.ProcessPoolExecutor(2) as ex:
        for i,m in enumerate(ex.map(tile,F)):
            M+=m
            if i%20==0:print(i,'of',len(F),round(time.time()-t),'s',flush=True)
    d={}
    for X,Y,n,_ in M:d.setdefault(X,[]).append(Y)
    json.dump(d,open(out+'/trees/index.json','w'),separators=(',',':'));n=[m[2] for m in M]
    print(len(M),'squares',sum(n),'trees; per square median',int(np.median(n)),'max',max(n),'; MB',round(sum(m[3] for m in M)/1e6,1),'largest KB',max(m[3] for m in M)//1000,';',round(time.time()-t),'s')
