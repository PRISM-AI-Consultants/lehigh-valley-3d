"""Terrain grid + orthophoto + water/road/rail mask per quadtree tile -> viewer/tiles/T_<tile>.js"""
import sys, io, numpy as np, geopandas as gpd, shapely, concurrent.futures as cf, time
from PIL import Image
from rasterio.features import rasterize
from rasterio.transform import from_origin
from lvconfig import *; import terrain as T, lvb
LANE = {"motorway": 3.7, "trunk": 3.6}; DEF = {"motorway": 2, "trunk": 2, "primary": 2, "secondary": 2, "tertiary": 2, "residential": 2.3, "unclassified": 2, "motorway_link": 1.4, "trunk_link": 1.4, "primary_link": 1.4, "secondary_link": 1.4, "tertiary_link": 1.4, "living_street": 1.6, "service": 1.2, "pedestrian": 1.3, "track": .8, "busway": 1.3}
def width(r):
    def num(v):
        try: v = float(str(v).split()[0]); return v if 0 < v < 60 else None
        except Exception: return None
    if num(r.width): return num(r.width), 1
    n = num(r.lanes) or DEF.get(r.highway, 0)
    return max(n*LANE.get(r.highway, 3.4), 2.5)+(1.6 if r.highway in ("motorway", "trunk") else .8), 0
A = L = None
def init():
    global A, L
    A = gpd.read_parquet(f"{CACHE}/osm_areas.parquet", columns=["natural", "water", "waterway", "landuse", "leisure", "geometry"]); A = A[(A.natural == "water") | A.waterway.isin(["riverbank", "dock"])]
    l = gpd.read_parquet(f"{CACHE}/osm_lines.parquet"); r = l[l.highway.isin(DEF) & (l.tunnel != "yes")].copy(); r["w"] = [width(x)[0] for x in r.itertuples()]; r["k"] = "road"
    s = l[(l.waterway.isin(["stream", "river", "canal"])) & l.tunnel.isna()].copy(); s["w"] = [2.4 if k == "stream" else 5 for k in s.waterway]; s["k"] = "water"
    t = l[l.railway == "rail"].copy(); t["w"] = 3.0; t["k"] = "rail"
    import pandas as pd; L = pd.concat([r, s, t])
def cov(shapes, x, y, s, px, ss=2):
    if not shapes: return np.zeros((px, px), "u1")
    a = rasterize([(g, 1) for g in shapes], (px*ss, px*ss), transform=from_origin(x, y+s, s/px/ss, s/px/ss), dtype="uint8")
    return (a.reshape(px, ss, px, ss).mean((1, 3))*255).astype("u1")
def build(j):
    l, x, y = j; s = SIZES[l]; f = f"{CACHE}/img/{tid(l,x,y)}.jpg"
    if not os.path.exists(f): return j, 0
    g = T.grid(l, x, y, 1); zb = float(np.floor(g.min())); px = {0: 1024, 1: 2048, 2: 2048}[l]
    mnw = {0: 9, 1: 2.5, 2: 0}[l]; a = A.cx[x:x+s, y:y+s]; k = L.cx[x:x+s, y:y+s]
    if l == 0: k = k[((k.k == "road") & k.highway.isin(["motorway", "trunk", "primary", "secondary", "motorway_link"])) | (k.waterway == "river")]
    def buf(q): return [q_.buffer(max(w, mnw)/2, cap_style=2 if l else 1) for q_, w in zip(q.geometry, q.w)]
    m = np.dstack([cov(list(a.geometry)+buf(k[k.k == "water"]), x, y, s, px), cov(buf(k[k.k == "road"]), x, y, s, px), cov(buf(k[k.k == "rail"]), x, y, s, px)])
    b = io.BytesIO(); Image.fromarray(m).save(b, "PNG", compress_level=7)
    q = np.round((g-zb)*50).astype("i4"); d = np.diff(q, axis=1, prepend=0).astype("i2")     # 2 cm quantised, row delta
    n = lvb.pack("T_"+tid(l, x, y), dict(l=l, x=x-E0, z=-(y+s-N0), s=s, st=GSTEP[l], n=g.shape[0]-2, zb=zb), {"h": d.ravel()}, f"{TILES}/T_{tid(l,x,y)}.js", {"img": open(f, "rb").read(), "mask": b.getvalue()})
    return j, n
if __name__ == "__main__":
    lv = [int(v) for v in sys.argv[1].split(",")]; force = "-f" in sys.argv; t = time.time()
    J = [(l, x, y) for l in lv for x, y in tiles(l) if force or not os.path.exists(f"{TILES}/T_{tid(l,x,y)}.js")]
    with cf.ProcessPoolExecutor(6, initializer=init) as ex: R = list(ex.map(build, J, chunksize=2))
    print(len(J), "jobs, built", sum(1 for _, n in R if n), round(sum(n for _, n in R)/1e6, 1), "MB", round(time.time()-t), "s")
