"""Independent alignment checks -> docs/alignment.json. Each check compares two sources that were made separately."""
import json, sys, time, io, zipfile, os, requests, numpy as np, geopandas as gpd, shapely, rasterio
from scipy import ndimage as nd; from rasterio.features import rasterize; from rasterio.transform import from_origin; from pyproj import Transformer
from lvconfig import *
OUT = f"{ROOT}/docs/alignment.json"; what = sys.argv[1]; res = {}; t0 = time.time()
pc = lambda v: dict(n=int(len(v)), median_m=round(float(np.median(v)), 2), p90_m=round(float(np.percentile(v, 90)), 2), rmse_m=round(float(np.sqrt(np.mean(np.square(v)))), 2))
if what == "roofs":      # OSM footprints (traced by mappers from imagery) against 2024 lidar roof edges
    j = json.load(open(f"{CACHE}/d24.json")); r = j.get("res", .5); top = np.load(f"{CACHE}/d24_top.npy", mmap_mode="r"); gnd = np.load(f"{CACHE}/d24_gnd.npy", mmap_mode="r"); x0, y1 = j["x0"], j["y1"]; H, W = top.shape
    b = gpd.read_parquet(f"{CACHE}/buildings_all.parquet").cx[x0+20:x0+W*r-20, y1-H*r+20:y1-20]; b = b[b.geometry.area.between(250, 9000)]; allb = rasterize([(q, 1) for q in b.geometry], (H, W), transform=from_origin(x0, y1, r, r), dtype="u1"); off, iou = [], []
    for q in b.geometry.sample(min(420, len(b)), random_state=1):
        a = q.bounds; i0, i1 = int((y1-a[3])/r)-12, int((y1-a[1])/r)+12; k0, k1 = int((a[0]-x0)/r)-12, int((a[2]-x0)/r)+12
        if i0 < 0 or k0 < 0 or i1 > H or k1 > W: continue
        g = np.asarray(gnd[i0:i1, k0:k1]); m = (np.nan_to_num(np.asarray(top[i0:i1, k0:k1]), nan=-99)-np.nanmedian(g) > 3.2).astype("f4"); f = rasterize([(q, 1)], m.shape, transform=from_origin(x0+k0*r, y1-i0*r, r, r), dtype="u1").astype("f4"); near = nd.binary_dilation(f > 0, iterations=8); other = (allb[i0:i1, k0:k1] > 0) & (f == 0)
        if (other & near).sum() > .10*f.sum() or (m*near).sum() < .6*f.sum(): continue          # need a free-standing building to see all its edges
        m = m*near; best = max(((np.roll(f, (dy, dx), (0, 1))*m).sum()/np.maximum(np.roll(f, (dy, dx), (0, 1)), m).sum(), dx, dy) for dx in range(-8, 9) for dy in range(-8, 9)); off.append((best[1]*r, -best[2]*r)); iou.append((f*m).sum()/np.maximum(f, m).sum())
    o = np.array(off); res = dict(what="OSM building footprints vs 2024 USGS lidar roof edges, downtown Allentown, free-standing buildings 250 to 9,000 m2", mean_shift_east_m=round(float(o[:, 0].mean()), 2), mean_shift_north_m=round(float(o[:, 1].mean()), 2), overlap_median=round(float(np.median(iou)), 3), **pc(np.hypot(*o.T)))
elif what == "benchmarks":
    R = {}; rows = []
    for nm, f, la, lo in (("abe", "dem1m_abe.tif", 40.615, -75.43), ("easton", "dem1m_easton.tif", 40.69, -75.22)):
        q = requests.get("https://geodesy.noaa.gov/api/nde/radial", params=dict(lat=la, lon=lo, radius=9, units="MILE"), headers=UA, timeout=50).json(); ds = rasterio.open(f"{CACHE}/{f}"); T = Transformer.from_crs(4269, 26918, always_xy=True)
        for m in q:
            try: e, n = T.transform(float(m["lon"]), float(m["lat"])); z = float(m["orthoHt"])
            except Exception: continue
            if "88" not in str(m.get("vertDatum", "")) or "ADJUSTED" not in str(m.get("vertSource", m.get("vertDatum", ""))).upper() and "ADJ" not in json.dumps(m).upper(): continue
            if "SCALED" in str(m.get("posSource", "")).upper(): continue
            v = next(ds.sample([(e, n)]))[0]
            if np.isfinite(v) and v > 0: rows.append((float(v)-z, m.get("pid"), str(m.get("stability", "")), str(m.get("setting", ""))[:60], m.get("posSource")))
    d = np.array([r[0] for r in rows]); res = dict(what="NGS survey marks with measured positions vs project terrain (marks set in walls, bridges and posts sit above ground)", bias_m=round(float(np.median(d)), 2), **pc(np.abs(d)), marks=[dict(pid=r[1], diff_m=round(r[0], 2), position=r[4]) for r in sorted(rows, key=lambda t: abs(t[0]))[:60]])
elif what in ("roads", "water"):
    D = f"{CACHE}/tiger"; os.makedirs(D, exist_ok=True); L = []
    for c in ("42077", "42095"):
        k = "ROADS" if what == "roads" else "AREAWATER"; f = f"{D}/{k}_{c}.zip"
        if not os.path.exists(f): r = requests.get(f"https://www2.census.gov/geo/tiger/TIGER2024/{k}/tl_2024_{c}_{k.lower()}.zip", headers=UA, timeout=80); r.raise_for_status(); open(f, "wb").write(r.content)
        L.append(gpd.read_file(f"zip://{f}").to_crs(CRS))
    import pandas as pd; T_ = pd.concat(L); rng = np.random.default_rng(1)
    if what == "roads":
        o = gpd.read_parquet(f"{CACHE}/osm_lines.parquet"); o = o[o.highway.isin(["primary", "secondary", "tertiary", "residential"])]; cty = gpd.read_file(f"{CACHE}/counties.geojson").to_crs(CRS).union_all(); g = o.geometry.values; g = g[rng.integers(0, len(g), 9000)]; P = shapely.line_interpolate_point(g, rng.random(len(g)), normalized=True); shapely.prepare(cty); P = P[shapely.contains(cty, P)]; s = shapely.STRtree(T_.geometry.values); d = s.query_nearest(P, return_distance=True, all_matches=False)[1]; res = dict(what="OpenStreetMap road centrelines vs US Census TIGER 2024 road centrelines, random points", **pc(d))
    else:
        w = T_[T_.FULLNAME.fillna("").str.contains("Lehigh Riv|Delaware Riv")].union_all(); f = next((p for p in ("osm_areas", "osm_polys", "osm_polygons", "water") if os.path.exists(f"{CACHE}/{p}.parquet")), None); o = gpd.read_parquet(f"{CACHE}/{f}.parquet") if f else None; col = [c for c in ("water", "natural", "kind") if o is not None and c in o.columns]; ow = o[(o.get("natural") == "water") | (o.get("water").notna() if "water" in o else False)] if o is not None else None; ow = ow[ow.intersects(w)].union_all(); b = shapely.line_interpolate_point(w.boundary, rng.random(4000), normalized=True); d = shapely.distance(b, ow.boundary); res = dict(what="Lehigh and Delaware river banks, OpenStreetMap vs US Census TIGER 2024", overlap=round(float(w.intersection(ow).area/w.area), 3), **pc(d[d < 400]))
elif what == "convert":
    import subprocess; rng = np.random.default_rng(2); P = np.c_[rng.uniform(424000, 496000, 2000), rng.uniform(4472000, 4536000, 2000)]; lo, la = Transformer.from_crs(26918, 4269, always_xy=True).transform(*P.T); js = "import {utmToLL,llToUtm} from './viewer/src/geo.js';const P=JSON.parse(require('fs').readFileSync(0));console.log(JSON.stringify(P.map(p=>[...utmToLL(p[0],p[1]),...llToUtm(p[2],p[3])])))".replace("require('fs')", "(await import('fs'))"); r = np.array(json.loads(subprocess.run(["node", "--input-type=module", "-e", js], input=json.dumps(np.c_[P, la, lo].tolist()), capture_output=True, text=True, cwd=ROOT, check=True).stdout)); res = dict(what="Viewer coordinate conversion vs PROJ, 2,000 random points", max_position_error_m=round(float(np.hypot((r[:, 0]-la)*111000, (r[:, 1]-lo)*84000).max()), 6), max_grid_error_m=round(float(np.hypot(*(r[:, 2:]-P).T).max()), 6))
elif what == "seam":
    import importlib; C = importlib.import_module("30_check_tiles"); n = {}; ext = {}
    for t in ("L1_456_4492", "L1_460_4492"):
        m, a = C.unpack(f"{TILES}/B_{t}.js"); ids = m["ids"]; t0_ = np.append(a["t0"], len(a["i"]))
        for i, v in enumerate(ids):
            if v.startswith("w317528825"): p = a["p"].reshape(-1, 4)[a["i"][t0_[i]:t0_[i+1]]]; X = p[:, 0]/8+m["x"]; n[f"{t}:{v}"] = int(t0_[i+1]-t0_[i])//3; ext[v] = [round(float(X.min()), 1), round(float(X.max()), 1)]
    b = gpd.read_parquet(f"{CACHE}/buildings_all.parquet").set_index("osm_id").loc["w317528825"].geometry.bounds; m, a = C.unpack(f"{TILES}/H_buildings.js"); f = np.array([q[0] for q in m["info"]]+[len(a["i"])//3]); k = [q[1] for q in m["info"]].index("w317528825"); I = a["i"].reshape(-1, 3)[f[k]:f[k+1]]; P = a["p"].reshape(-1, 3); T3 = np.sort(np.round(P[I], 2).reshape(len(I), -1), 1); dup = len(T3)-len(np.unique(T3, axis=0)); H = json.load(open(f"{TILES}/hero.json"))["replaces"]
    both = set(C.unpack(f"{TILES}/B_L1_456_4492.js")[0]["ids"]) & set(C.unpack(f"{TILES}/B_L1_460_4492.js")[0]["ids"]); res = dict(what="PPL Center at the x=0 tile seam", tiles_holding_it=n, east_west_extent_model_m=ext, east_west_extent_source_m=[round(b[0]-E0, 1), round(b[2]-E0, 1)], ids_in_both_tiles=len(both), coincident_triangles_detail=int(dup), detail_extent_m=[round(float(P[I][:, :, 0].min()), 1), round(float(P[I][:, :, 0].max()), 1)])
elif what == "share":
    import glob, importlib; C = importlib.import_module("30_check_tiles"); cty = gpd.read_file(f"{CACHE}/counties.geojson").to_crs(CRS); b = gpd.read_parquet(f"{CACHE}/buildings_all.parquet"); pt = b.geometry.representative_point(); u = cty.union_all(); shapely.prepare(u); inn = set(b.osm_id[shapely.contains(u, pt.values)]); cnt = {}
    for f in glob.glob(f"{TILES}/B_*.js"):
        m, a = C.unpack(f)
        for i, s in zip(m["ids"], a["s"]):
            if i.split("#")[0] in inn: cnt[int(s)] = cnt.get(int(s), 0)+1
    t = sum(cnt.values()); res = dict(what="Height source for buildings inside Lehigh and Northampton counties", total=t, measured_share=round((cnt.get(1, 0)+cnt.get(2, 0)+cnt.get(6, 0))/t, 4), by_code=cnt)
json.dump(res, open(f"{CACHE}/al_{what}.json", "w"), indent=1); print(what, json.dumps({k: v for k, v in res.items() if k != "marks"}), round(time.time()-t0), "s")
