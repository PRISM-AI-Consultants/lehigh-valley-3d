"""Bridge decks for both counties. Plan: OSM bridge ways. Deck height MEASURED from 2019 USGS lidar class 17 (bridge deck) where returns exist, otherwise a straight span between the two ground ends (INFERRED).
Width from lane tags or a class default, piers and parapets are INFERRED. -> viewer/tiles/BR.js, .cache/bridges.npz"""
import time, json, numpy as np, geopandas as gpd, shapely, glob, os, lvb; from scipy.spatial import cKDTree
from lvconfig import *; import terrain as TR
t0 = time.time(); DT = np.dtype([("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("c", "u1"), ("r", "u1")]); P = []
for f in glob.glob(f"{CACHE}/pts/L1_*.bin"):
    _, x, y = os.path.basename(f)[:-4].split("_"); a = np.memmap(f, DT, mode="r"); b = np.array(a[np.asarray(a["c"]) == 17]); P.append(np.c_[b["x"]+int(x)*1000., b["y"]+int(y)*1000., b["z"]])
P = np.concatenate(P); tk = cKDTree(P[:, :2]); L = gpd.read_parquet(f"{CACHE}/osm_lines.parquet"); cty = gpd.read_file(f"{CACHE}/counties.geojson").to_crs(CRS).union_all().buffer(150)
B = L[L.bridge.notna() & (L.bridge != "no") & (L.highway.notna() | L.railway.notna())]; B = B[B.intersects(cty) & (B.length > 4) & (B.highway != "steps") & ~B.railway.isin(["miniature", "dismantled"])]
WD = dict(motorway=11.5, trunk=11, primary=11, secondary=10, tertiary=9.5, residential=8.5, unclassified=8, service=6, motorway_link=7.5, trunk_link=7.5, primary_link=7.5, footway=3, path=2.6, cycleway=3.2, track=4)
V, C, I, META = [], [], [], []; nv = 0
def quad(a, b, c, d, col, s):
    global nv
    V.extend((a, b, c, d)); C.extend([(*col, s)]*4); I.extend((nv, nv+1, nv+2, nv, nv+2, nv+3)); nv += 4
nm = 0
F8 = shapely.Polygon(json.load(open(f"{DATA}/eighth_bridge.json"))["footprint"]).buffer(4); B = B[(B.osm_id.astype(str) != "96567354") & ~(B.geometry.intersection(F8).length > .6*B.length)]
for r in B.itertuples():      # the Eighth Street Bridge comes from 15_eighth_bridge.py
    g = shapely.line_merge(r.geometry); g = max(shapely.get_parts(g), key=lambda q: q.length); Ln = g.length; n = max(2, int(round(Ln/6))+1); s = np.linspace(0, Ln, n); xy = shapely.get_coordinates(shapely.line_interpolate_point(g, s)); rail = isinstance(r.railway, str); road = isinstance(r.highway, str)
    w = 5. if rail and not road else WD.get(r.highway, 7.)
    try: w = max(w, float(r.lanes)*3.5+(1.6 if float(r.lanes) > 1 else 1.)) if road and w > 5 else w
    except (TypeError, ValueError): pass
    ze = TR.zbest(xy[:, 0], xy[:, 1]); z = np.full(n, np.nan)
    for k, q in enumerate(tk.query_ball_point(xy, max(5., w/2))):
        if len(q) >= 3: z[k] = np.median(P[q, 2])
    ok = np.isfinite(z)
    if ok.sum() >= 2 or (ok.sum() == 1 and n < 6):
        res = np.abs(z[ok]-np.poly1d(np.polyfit(s[ok], z[ok], min(2, ok.sum()-1)))(s[ok])); kk = np.flatnonzero(ok)[res < 2.5]
        zz = np.interp(s, s[kk], z[kk]) if len(kk) else np.interp(s, [0, Ln], ze[[0, -1]]); src = 1; nm += 1
        if n > 6: zz = np.convolve(np.r_[zz[0], zz, zz[-1]], [.25, .5, .25], "valid")
    else:
        if rail and r.railway != "rail": continue
        zz = np.interp(s, [0, Ln], ze[[0, -1]]); src = 5
    META.append(dict(id=str(r.osm_id), name=r.name if isinstance(r.name, str) else "", length=round(Ln, 1), width=round(w, 1), source="lidar 2019" if src == 1 else "inferred", max_clearance=round(float((zz-ze).max()), 1), n17=int(ok.sum())))
    d = np.gradient(xy, axis=0); d /= np.hypot(*d.T)[:, None]; nn = np.c_[-d[:, 1], d[:, 0]]; Lf, Rt = xy+nn*w/2, xy-nn*w/2; f = lambda q, h: (q[0]-E0, h, N0-q[1]); th = 1.5 if Ln > 40 else .8; pr = 1.0 if w > 4 else 1.1; top = (92, 86, 80) if rail and not road else (96, 95, 92) if w > 5 else (150, 146, 138); cc = (164, 160, 150); lift = .12
    for k in range(n-1):
        a, b, h0, h1 = k, k+1, zz[k]+lift, zz[k+1]+lift; quad(f(Rt[a], h0), f(Rt[b], h1), f(Lf[b], h1), f(Lf[a], h0), top, src); quad(f(Lf[a], h0-th), f(Lf[b], h1-th), f(Rt[b], h1-th), f(Rt[a], h0-th), cc, 5)
        for E_, sg in ((Rt, 1), (Lf, -1)):
            i_ = E_-nn*(-.3 if sg > 0 else .3); o = [f(E_[a], h0-th), f(E_[b], h1-th), f(E_[b], h1+pr), f(E_[a], h0+pr)]; quad(*(o if sg > 0 else o[::-1]), cc, 5); o = [f(i_[b], h1), f(i_[a], h0), f(i_[a], h0+pr), f(i_[b], h1+pr)]; quad(*(o if sg > 0 else o[::-1]), cc, 5); o = [f(E_[a], h0+pr), f(E_[b], h1+pr), f(i_[b], h1+pr), f(i_[a], h0+pr)]; quad(*(o if sg > 0 else o[::-1]), cc, 5)
    if Ln > 38:
        for u in np.linspace(0, Ln, max(2, int(round(Ln/34)))+1)[1:-1]:
            k = int(np.argmin(abs(s-u)))
            if zz[k]-ze[k] < 3: continue
            hw, t_ = w*.36, .8; q = [xy[k]+nn[k]*a_*hw+d[k]*b_*t_ for a_, b_ in ((-1, -1), (-1, 1), (1, 1), (1, -1))]; q = q if shapely.is_ccw(shapely.LinearRing(q)) else q[::-1]
            for a_ in range(4): b_ = (a_+1) % 4; quad(f(q[a_], ze[k]-1.5), f(q[b_], ze[k]-1.5), f(q[b_], zz[k]-th+.12), f(q[a_], zz[k]-th+.12), cc, 5)
K = np.load(f"{CACHE}/eighth_bridge.npz"); J8 = json.load(open(f"{DATA}/eighth_bridge.json")); META.append(dict(id=J8["id"], name=J8["name"], length=J8["length_m"], width=round(J8["rail_to_rail_m"]+.5, 1), source="lidar 2024, landmark model", max_clearance=J8["max_height_above_ground_m"], n17=0)); nm += 1
V, C, I = np.r_[np.array(V, "f4"), K["p"]], np.r_[np.array(C, "u1"), K["c"]], np.r_[np.array(I, "u4"), K["i"]+len(V)].astype("u4"); sz = lvb.pack("BR", dict(n=len(META)), dict(p=V.ravel(), c=C.ravel(), i=I), f"{TILES}/BR.js"); np.savez_compressed(f"{CACHE}/bridges.npz", p=V, c=C, i=I); json.dump(META, open(f"{DATA}/bridges.json", "w"))
print("class 17 returns", len(P), "bridges", len(META), "measured", nm, "tris", len(I)//3, "MB", round(sz/1e6, 1), round(time.time()-t0), "s"); [print(m) for m in sorted(META, key=lambda m: -m["max_clearance"])[:8]]; [print(m) for m in META if "Fahy" in m["name"] or "Hill to" in m["name"] or "Hartzell" in m["name"]]
