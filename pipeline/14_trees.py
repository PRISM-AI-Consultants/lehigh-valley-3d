"""Tree crowns around downtown Allentown, Bethlehem and Easton, outside the Hamilton detail block. MEASURED: position, top height, spacing, from vegetation returns of the 2024 USGS lidar (1.6 km window) and, beyond it, unclassified canopy returns of the 2019 lidar within 2.6 km.
INFERRED: crown shape and species look. -> viewer/tiles/TR*.js"""
import json, time, glob, laspy, numpy as np, geopandas as gpd, shapely, lvb, scipy.ndimage as nd, concurrent.futures as cf
from pyproj import Transformer; from rasterio.features import rasterize; from rasterio.transform import from_origin; from scipy.spatial import cKDTree
from lvconfig import *; import terrain as TR_
SETS = dict(TR=((460000., 4494500.), 2600.), TR_beth=((468200., 4496600.), 3000.), TR_easton=((482400., 4504200.), 2600.))
def rd(f):
    l = laspy.read(f); c = np.asarray(l.classification); m = (c >= 3) & (c <= 5); E, N = Transformer.from_crs("EPSG:2272", CRS, always_xy=True).transform(np.asarray(l.x)[m], np.asarray(l.y)[m]); return np.c_[E, N, np.asarray(l.z)[m]*1200/3937].astype("f8"), dict(zip(*[v.tolist() for v in np.unique(c, return_counts=True)]))
def crowns(P, r, win, minh, no, C0, RAD):
    x0, y1 = C0[0]-RAD, C0[1]+RAD; W = int(2*RAD/r); h = P[:, 2]-TR_.zbest(P[:, 0], P[:, 1]); i, j = ((y1-P[:, 1])/r).astype(int), ((P[:, 0]-x0)/r).astype(int); ok = (h > minh) & (h < 36) & (i >= 0) & (j >= 0) & (i < W) & (j < W); i, j, h = i[ok], j[ok], h[ok]; g = np.zeros((W, W), "f4"); np.maximum.at(g, (i, j), h)
    g[rasterize(no, (W, W), transform=from_origin(x0, y1, r, r), dtype="u1") > 0] = 0; s = nd.gaussian_filter(nd.maximum_filter(g, max(3, int(1.5/r)|1)), .8/r if r < 1 else .7); k = int(round(win/r))|1; pk = (s == nd.maximum_filter(s, k)) & (s > minh*.8); cov = nd.uniform_filter((g > minh*.8).astype("f4"), k); a, b = np.nonzero(pk & (cov > (.25 if r < 1 else .16))); return np.c_[x0+(b+.5)*r, y1-(a+.5)*r, np.maximum(nd.maximum_filter(g, k)[a, b], minh)]
DT = np.dtype([("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("c", "u1"), ("r", "u1")])
def city(nm):
    """One set of trees per city: TR (Allentown, 2024 then 2019 lidar), TR_beth and TR_easton (2019 lidar)."""
    C0, RAD = SETS[nm]; t0 = time.time(); bx = (C0[0]-RAD, C0[1]-RAD, C0[0]+RAD, C0[1]+RAD); b = gpd.read_parquet(f"{CACHE}/buildings_all.parquet", columns=["geometry"]).cx[bx[0]:bx[2], bx[1]:bx[3]]; L = gpd.read_parquet(f"{CACHE}/osm_lines.parquet").cx[bx[0]:bx[2], bx[1]:bx[3]]; A_ = gpd.read_parquet(f"{CACHE}/osm_areas.parquet", columns=["natural", "waterway", "geometry"]).cx[bx[0]:bx[2], bx[1]:bx[3]]; water = [*A_[(A_.natural == "water") | (A_.waterway == "riverbank")].geometry.buffer(0)]
    no = [(q, 1) for q in [*b.geometry.buffer(1.), *L[L.bridge.notna()].geometry.buffer(11), shapely.Polygon(json.load(open(f"{DATA}/eighth_bridge.json"))["footprint"]).buffer(3), *[w.buffer(-2) for w in water if not w.buffer(-2).is_empty]]]; Q = []
    for x in range(int(bx[0]//4000*4000), int(bx[2]), 4000):
        for y in range(int(bx[1]//4000*4000), int(bx[3]), 4000): f = f"{CACHE}/pts/{tid(1, x, y)}.bin"; a = np.fromfile(f, DT) if os.path.exists(f) else np.zeros(0, DT); a = a[a["c"] == 1]; Q.append(np.c_[a["x"].astype("f8")+x, a["y"].astype("f8")+y, a["z"]])
    B2 = crowns(np.concatenate(Q), 2., 7., 4., no, C0, RAD); chk = None
    if nm == "TR":
        with cf.ThreadPoolExecutor(2) as ex: P = np.concatenate([r[0] for r in ex.map(rd, sorted(glob.glob(f"{CACHE}/d24/*.laz")))])
        J = json.load(open(f"{CACHE}/d24.json")); wx = (J["x0"], J["y1"]-J["H"]*J["res"], J["x0"]+J["W"]*J["res"], J["y1"]); A = crowns(P, .5, 5.0, 2.5, no, C0, RAD); inw = lambda q: (q[:, 0] > wx[0]) & (q[:, 0] < wx[2]) & (q[:, 1] > wx[1]) & (q[:, 1] < wx[3]); T = np.r_[np.c_[A, np.zeros(len(A))], np.c_[B2, np.ones(len(B2))]]; T = T[(T[:, 3] == 0) | ~inw(T)]
        o = B2[inw(B2)]; d, i = cKDTree(A[:, :2]).query(o[:, :2]); g = d < 4; e = o[g, 2]-A[i[g], 2]; chk = dict(what="2019 lidar trees against 2024 lidar trees where both exist, downtown Allentown", trees_2019=len(o), matched_within_4m=round(float(g.mean()), 3), position_median_m=round(float(np.median(d[g])), 2), height_bias_m=round(float(np.median(e)), 2), height_median_abs_m=round(float(np.median(abs(e))), 2), height_p90_abs_m=round(float(np.percentile(abs(e), 90)), 2))
    else: T = np.c_[B2, np.ones(len(B2))]
    roads = L[L.highway.notna() & ~L.highway.isin(["footway", "path", "steps", "cycleway", "track"])].geometry.buffer(3.).union_all(); shapely.prepare(roads); hr = json.load(open(f"{TILES}/hero.json"))["rect"]; T = T[~((T[:, 0]-E0 > hr[0]) & (T[:, 0]-E0 < hr[2]) & (N0-T[:, 1] > hr[1]) & (N0-T[:, 1] < hr[3]))]; T = T[~shapely.contains_xy(roads, T[:, 0], T[:, 1])]
    d = cKDTree(T[:, :2]).query(T[:, :2], 2)[0][:, 1]; z = T[:, 2]; R = np.clip(np.maximum(np.minimum(d*.7, z*.42), z*.22), 1.2, 6.5); O = np.c_[T[:, 0]-E0, TR_.zbest(T[:, 0], T[:, 1]), N0-T[:, 1], z, R].astype("f4"); sz = lvb.pack(nm, dict(n=len(O), cx=C0[0]-E0, cz=N0-C0[1], r=RAD), dict(t=O.ravel()), f"{TILES}/{nm}.js")
    return nm, dict(total=len(O), from_2024=int((T[:, 3] == 0).sum()), from_2019=int((T[:, 3] == 1).sum()), height_p10_p50_p90=np.percentile(z, [10, 50, 90]).round(1).tolist(), mb=round(sz/1e6, 2), seconds=round(time.time()-t0), check=chk)
if __name__ == "__main__":
    with cf.ProcessPoolExecutor(3) as ex: R = dict(ex.map(city, SETS))
    for k, v in R.items(): print(k, v)
    json.dump(R, open(f"{CACHE}/trees.json", "w"), indent=1)
