"""Stream USGS 3DEP lidar (public domain, EPT on usgs-lidar-public) and keep compact point samples per 4 km tile.
Every node down to ~6 m spacing, plus ~3 m nodes where buildings are dense. Raw LAZ is never written to disk.
Output: .cache/pts/<tile>.bin records (u2 dx/cm*?, ...) see DT. Resumable by chunk."""
import json, os, sys, io, time, requests, numpy as np, laspy, concurrent.futures as cf, threading, geopandas as gpd, shapely
from pyproj import Transformer
from lvconfig import *
name, maxall, maxdense, cover = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
DT = np.dtype([("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("c", "u1"), ("r", "u1")])   # tile-local x,y (m), NAVD88 z, class, return code
B = f"https://s3-us-west-2.amazonaws.com/usgs-lidar-public/{name}/"; out = f"{CACHE}/pts"; os.makedirs(out, exist_ok=True)
b = json.load(open(f"{CACHE}/ept_{name}.json"))["bounds"]; W = b[3]-b[0]
nodes = json.load(open(f"{CACHE}/nodes_{name}.json"))
tr = Transformer.from_crs(3857, CRS, always_xy=True)
bl = gpd.read_parquet(f"{CACHE}/osm_areas.parquet", columns=["building", "geometry"]); bl = bl[bl.building.notna()]
c = bl.geometry.representative_point().to_crs(3857); H, _, _ = np.histogram2d(c.x, c.y, bins=[np.arange(2**9+1)*W/2**9+b[0], np.arange(2**9+1)*W/2**9+b[1]])
srt = np.sort(H.ravel())[::-1]; thr = srt[np.searchsorted(np.cumsum(srt), cover*srt.sum())]
def want(k):
    d, x, y, z = map(int, k.split("-"))
    if d <= maxall: return True
    if d > maxdense: return False
    return H[x >> (d-9), y >> (d-9)] >= max(thr, 1)
ks = sorted((k for k in nodes if want(k)), key=lambda k: (int(k.split("-")[0]), k))
donef = f"{out}/done_{name}.txt"; done = set(open(donef).read().split()) if os.path.exists(donef) else set()
todo = [k for k in ks if k not in done]
print(name, "nodes", len(ks), "todo", len(todo), "Mpts", sum(nodes[k] for k in todo)/1e6, "dense thr", thr, flush=True)
S = requests.Session(); S.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=48)); by = 0
def fetch(k):
    global by
    for a in range(5):
        try:
            r = S.get(B+f"ept-data/{k}.laz", timeout=30); r.raise_for_status(); by += len(r.content); break
        except Exception: time.sleep(1+a)
    else: return k, None
    l = laspy.read(io.BytesIO(r.content)); X, Y = tr.transform(np.asarray(l.x), np.asarray(l.y))
    cl = np.asarray(l.classification); m = (X > XMIN) & (X < XMAX) & (Y > YMIN) & (Y < YMAX) & (cl != 7) & (cl != 18)
    return k, (X[m], Y[m], np.asarray(l.z)[m], cl[m], (np.asarray(l.return_number)*16+np.asarray(l.number_of_returns))[m].astype("u1"))
t = time.time(); fail = 0; CH = 256
with cf.ThreadPoolExecutor(40) as ex:
    for i in range(0, len(todo), CH):
        res = list(ex.map(fetch, todo[i:i+CH])); ok = [r for r in res if r[1] is not None]; fail += len(res)-len(ok)
        X, Y, Z, C, R = (np.concatenate([r[1][j] for r in ok]) for j in range(5))
        tx = ((X-XMIN)//4000).astype(int); ty = ((Y-YMIN)//4000).astype(int); key = tx*100+ty; o = np.argsort(key, kind="stable"); u, s = np.unique(key[o], return_index=True)
        for kk, idx in zip(u, np.split(o, s[1:])):
            x0, y0 = XMIN+kk//100*4000, YMIN+kk % 100*4000; a = np.empty(len(idx), DT)
            a["x"], a["y"], a["z"], a["c"], a["r"] = X[idx]-x0, Y[idx]-y0, Z[idx], C[idx], R[idx]
            with open(f"{out}/{tid(1,x0,y0)}.bin", "ab") as f: a.tofile(f)
        with open(donef, "a") as f: f.write("\n".join(r[0] for r in ok)+"\n")
        if (i//CH) % 4 == 0: print(i+len(res), "/", len(todo), round(by/1e6), "MB", round(time.time()-t), "s fail", fail, flush=True)
print("done", round(by/1e6), "MB fail", fail, round(time.time()-t), "s")
