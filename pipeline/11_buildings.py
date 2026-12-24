"""Every building footprint -> height evidence -> mesh, per 4 km tile. A building belongs to exactly ONE tile (by its interior point),
so footprints that straddle a tile line are never clipped or duplicated.
Height source codes: 1 lidar 2019 (>=8 roof hits) | 2 lidar 2019 sparse (3-7) | 3 OSM height tag | 4 OSM levels x 3.2 m | 5 inferred from class/size | 6 lidar 2024"""
import sys, numpy as np, geopandas as gpd, pandas as pd, shapely, mapbox_earcut as ec, concurrent.futures as cf, time, re, json
from rasterio.features import rasterize
from rasterio.transform import from_origin
from lvconfig import *; import terrain as T, lvb, massing as M
PT = np.dtype([("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("c", "u1"), ("r", "u1")])
def load():
    f = f"{CACHE}/buildings_all.parquet"
    if os.path.exists(f): return gpd.read_parquet(f)
    a = gpd.read_parquet(f"{CACHE}/osm_areas.parquet"); a = a[a.building.notna() & (a.building != "no") & (a.location != "underground")]
    o = a[["osm_id", "building", "name", "height", "min_height", "building:levels", "roof:shape", "geometry"]].rename(columns={"building:levels": "levels", "roof:shape": "roof"}); o["fp"] = "osm"
    v = pd.read_parquet(f"{CACHE}/overture_bld.parquet"); v = v[~v.src.str.contains("OpenStreetMap")]
    v = gpd.GeoDataFrame({"osm_id": v.id, "building": v["class"].fillna("yes"), "name": v.name, "fp": v.src.str.split().str[0].str.lower()}, geometry=shapely.from_wkb(v.wkb.values), crs=4326).to_crs(CRS)
    v = v.cx[XMIN:XMAX, YMIN:YMAX]; t = shapely.STRtree(o.geometry.values); q = t.query(v.geometry.values, predicate="intersects")
    v = v[~np.isin(np.arange(len(v)), q[0])]                                       # only true gaps, nothing that touches an OSM footprint
    b = pd.concat([o, v], ignore_index=True); b = b[b.geometry.area > 8].copy()
    b["geometry"] = shapely.simplify(shapely.make_valid(b.geometry.values), .15)
    b = b.explode(index_parts=False); b = b[(b.geom_type == "Polygon") & (b.geometry.area > 8)].reset_index(drop=True)
    k = b.groupby("osm_id").cumcount(); b["osm_id"] = b.osm_id.astype(str)+np.where(k > 0, "#"+(k+1).astype(str), ""); assert b.osm_id.is_unique
    p = b.representative_point(); b["tx"] = ((p.x-XMIN)//4000).astype(int); b["ty"] = ((p.y-YMIN)//4000).astype(int)
    b = b[(b.tx >= 0) & (b.ty >= 0) & (p.x < XMAX) & (p.y < YMAX)]; b.to_parquet(f); return b
def num(s):
    if s is None or s != s: return None
    m = re.match(r"\s*([\d.]+)\s*('|ft)?", str(s)); 
    return None if not m else float(m[1])*(0.3048 if m[2] else 1)
STY = {**dict.fromkeys(["house", "detached", "semidetached_house", "terrace", "residential", "bungalow", "farm"], 1), **dict.fromkeys(["apartments", "dormitory", "hotel"], 2), **dict.fromkeys(["office", "commercial", "retail", "bank", "supermarket"], 3),
       **dict.fromkeys(["industrial", "warehouse", "manufacture", "hangar", "stadium"], 4), **dict.fromkeys(["church", "chapel", "cathedral", "synagogue", "mosque"], 5), **dict.fromkeys(["school", "university", "college", "hospital", "government", "civic", "public", "museum"], 6),
       **dict.fromkeys(["garage", "garages", "shed", "barn", "carport", "roof", "greenhouse", "farm_auxiliary", "stable"], 7), "parking": 8}
def infer(a, st): return {1: 6.5, 2: 10, 3: 6, 4: 9, 5: 11, 6: 9, 7: 3.2, 8: 12}.get(st, 3.2 if a < 45 else 6 if a < 350 else 7.5)
def ring_ccw(c): return c if np.sum((c[1:, 0]-c[:-1, 0])*(c[1:, 1]+c[:-1, 1])) < 0 else c[::-1]
def job(j):
    tx, ty, b = j; x0, y0 = XMIN+tx*4000, YMIN+ty*4000; name = tid(1, x0, y0); f = f"{CACHE}/pts/{name}.bin"
    g = b.geometry.values; n = len(b); hs = np.zeros((n, 4)); cnt = np.zeros(n, int); frac = np.zeros(n)
    if os.path.exists(f):
        P = np.fromfile(f, PT); lab = rasterize(((q, i+1) for i, q in enumerate(g)), (4200, 4200), transform=from_origin(x0-100, y0+4100, 1, 1), dtype="int32")
        i = lab[np.clip((4100-P["y"]).astype(int), 0, 4199), np.clip((P["x"]+100).astype(int), 0, 4199)]; m = i > 0; P = P[m]; i = i[m]-1
        hag = P["z"]-T.zbest(P["x"].astype(float)+x0, P["y"].astype(float)+y0); o = np.lexsort((hag, i)); i = i[o]; hag = hag[o]
        st = np.searchsorted(i, np.arange(n+1))
        for k in range(n):
            h = hag[st[k]:st[k+1]]; hi = h[(h > 1.8) & (h < 140)]
            cnt[k] = len(hi); frac[k] = len(hi)/max(len(h), 1)
            if len(hi) >= 3: hs[k] = np.percentile(hi, [12, 50, 80, 95])
        PX, PY, PZ = P["x"][o].astype(float)+x0, P["y"][o].astype(float)+y0, P["z"][o].astype(float); PH = hag
    M.d24(); step = 0
    V, UV, C, I = [], [], [], []; nv = 0; ni = 0; tri0 = []; H = []; S = []; G = []; names = {}
    zb = float(np.floor(T.grid(1, x0, y0).min()))-8
    for k, (q, r) in enumerate(zip(g, b.itertuples())):
        sty = STY.get(r.building, 0); A = q.area; lv = num(r.levels); th = num(r.height); p10, p50, p80, p95 = hs[k]; gable = 0.; LV = None; g0 = float(T.zbest(np.array([q.centroid.x]), np.array([q.centroid.y]))[0]); new = False
        _, dm = M.d24()
        if dm and dm["x0"] < q.centroid.x < dm["x0"]+dm["W"]*.5 and dm["y1"]-dm["H"]*.5 < q.centroid.y < dm["y1"]:
            fE, fN, ins, fT = M.frame(q, .5); z_ = M.sample_d24(fE, fN); h_ = z_[ins & np.isfinite(z_)]-g0; hi = h_[h_ > 1.8]
            if len(hi) >= 12 and len(hi) > .4*ins.sum(): new = True; p10, p50, p80, p95 = np.percentile(hi, [12, 50, 80, 95]); cnt[k] = len(hi); frac[k] = len(hi)/ins.sum()
        if cnt[k] >= 3 and frac[k] >= .35:
            src = 6 if new else 1 if cnt[k] >= 8 else 2; top = p50
            c = np.asarray(q.minimum_rotated_rectangle.exterior.coords) if A < 420 and len(q.interiors) == 0 else None
            if c is not None and src in (1, 6) and A > 40 and (p95-p10) > 1.3 and p50 < 14 and r.roof not in ("flat",) and A/shapely.area(q.minimum_rotated_rectangle) > .72:
                gable = min(p95-p10, 5.0)*1.1; top = max(p10-.05*gable, 2.2)
            else:
                top = p80 if p95-p10 > 6 and A > 600 else p50
                if A > 160 and p95-p10 > 2.6 and src in (1, 6):
                    if new: LV = M.levels(z_, ins, .5, q=q, T=fT)
                    elif cnt[k] >= 40:
                        sl = slice(st[k], st[k+1]); mm = PH[sl] > 1.8; rs = 1.5 if (mm.sum()/A) > .5 else 2.5; fE, fN, ins, fT = M.frame(q, rs); _, _, _, _, z_ = M.bin_points(q, rs, PX[sl][mm], PY[sl][mm], PZ[sl][mm]); LV = M.levels(z_, ins, rs, sep=2.8, mina=40, q=q, T=fT)
                    if LV and len(LV) > 1: step += 1; top = max(z for _, z in LV)-g0
                    else: LV = None
        elif th: src, top = 3, th
        elif lv: src, top = 4, lv*3.2+.6
        else: src, top = 5, infer(A, sty)
        if r.building == "roof" and src > 2: top = 4
        ext = ring_ccw(np.asarray(q.exterior.coords)); rings = [ext]+[ring_ccw(np.asarray(h.coords))[::-1] for h in q.interiors]
        zg = T.zbest(ext[:, 0], ext[:, 1]); base = zg.min()-.6; ztop = (max(z for _, z in LV) if LV else zg.mean()+top); tri0.append(ni); H.append(top+gable); S.append(src); seed = (hash((round(q.centroid.x), round(q.centroid.y))) & 255)
        if isinstance(r.name, str) and r.name: names[k] = r.name
        def put(P, uv, kind, idx):
            nonlocal nv, ni
            V.append(P); UV.append(uv); C.append(np.tile(np.array([[kind, sty, src, seed]], "u1"), (len(P), 1))); I.append(np.asarray(idx, "u4").ravel()+nv); nv += len(P); ni += np.size(idx)
        zr = None
        if gable:
            d = np.hypot(*(c[1:4]-c[:3]).T); u = (c[1]-c[0])/d[0] if d[0] >= d[1] else (c[2]-c[1])/d[1]; w = min(d[0], d[1])/2; nrm = np.array([-u[1], u[0]]); ctr = c[:4].mean(0)
            zr = lambda P: ztop+gable*np.clip(1-np.abs((P-ctr)@nrm)/max(w, .1), 0, 1)
        if LV:                                                                      # measured stepped massing: one prism per roof level, shared edges
            for pp, zt in LV:
                rr = [ring_ccw(np.asarray(pp.exterior.coords))]+[ring_ccw(np.asarray(h.coords))[::-1] for h in pp.interiors]
                for rg in rr:
                    a_, b_ = rg[:-1], rg[1:]; L = np.hypot(*(b_-a_).T); m = len(L); cu = np.cumsum(L)-L
                    Pw = np.stack([np.c_[a_, np.full(m, base)], np.c_[b_, np.full(m, base)], np.c_[b_, np.full(m, zt)], np.c_[a_, np.full(m, zt)]], 1).reshape(-1, 3); uv = np.stack([np.c_[cu, np.zeros(m)], np.c_[cu+L, np.zeros(m)], np.c_[cu+L, np.full(m, zt-base)], np.c_[cu, np.full(m, zt-base)]], 1).reshape(-1, 2); e = np.arange(m)[:, None]*4; put(Pw, uv, 0, np.c_[e, e+1, e+2, e, e+2, e+3])
                co = np.concatenate([x[:-1] for x in rr]); en = np.cumsum([len(x)-1 for x in rr]).astype("u4"); put(np.c_[co, np.full(len(co), zt)], np.zeros((len(co), 2)), 1, ec.triangulate_float64(co, en).reshape(-1, 3))
            continue
        for rg in rings:                                                            # walls
            if zr is not None:                                                      # split wall edges at the ridge line so gable ends rise to the ridge
                s = (rg-ctr)@nrm; out = [rg[0]]
                for a_, b_, sa, sb in zip(rg[:-1], rg[1:], s[:-1], s[1:]):
                    if sa*sb < -1e-6: out.append(a_+(b_-a_)*sa/(sa-sb))
                    out.append(b_)
                rg = np.array(out)
            a_, b_ = rg[:-1], rg[1:]; L = np.hypot(*(b_-a_).T); m = len(L); za = zr(a_) if zr else np.full(m, ztop); zb_ = zr(b_) if zr else np.full(m, ztop); cu = np.cumsum(L)-L
            P = np.stack([np.c_[a_, np.full(m, base)], np.c_[b_, np.full(m, base)], np.c_[b_, zb_], np.c_[a_, za]], 1).reshape(-1, 3)
            uv = np.stack([np.c_[cu, np.zeros(m)], np.c_[cu+L, np.zeros(m)], np.c_[cu+L, zb_-base], np.c_[cu, za-base]], 1).reshape(-1, 2)
            e = np.arange(m)[:, None]*4; put(P, uv, 0, np.c_[e, e+1, e+2, e, e+2, e+3])
        if zr is not None:                                                          # two roof planes cut along the ridge
            big = 200; r0 = ctr-u*big; r1 = ctr+u*big
            for sg in (1, -1):
                h = shapely.Polygon([r0, r1, r1+sg*nrm*big, r0+sg*nrm*big]).intersection(q)
                for pp in getattr(h, "geoms", [h]):
                    if pp.geom_type != "Polygon" or pp.area < .5: continue
                    co = np.asarray(pp.exterior.coords)[:-1]; co = co if shapely.is_ccw(pp.exterior) else co[::-1]
                    put(np.c_[co, zr(co)], np.c_[(co-ctr)@u+100, np.abs((co-ctr)@nrm)], 2, ec.triangulate_float64(co, np.array([len(co)], "u4")).reshape(-1, 3))
        else:
            co = np.concatenate([x[:-1] for x in rings]); en = np.cumsum([len(x)-1 for x in rings]).astype("u4")
            put(np.c_[co, np.full(len(co), ztop)], np.zeros((len(co), 2)), 1, ec.triangulate_float64(co, en).reshape(-1, 3))
    if not V: return name, 0, [], 0, 0
    V = np.concatenate(V); UV = np.concatenate(UV); C = np.concatenate(C); I = np.concatenate(I)
    # orient every triangle outward/up is guaranteed by ring order; earcut may flip, so fix roofs
    t3 = I.reshape(-1, 3); rf = C[t3[:, 0], 0] > 0; a, b2, c2 = V[t3[:, 0]], V[t3[:, 1]], V[t3[:, 2]]; nz = (b2[:, 0]-a[:, 0])*(c2[:, 1]-a[:, 1])-(b2[:, 1]-a[:, 1])*(c2[:, 0]-a[:, 0]); fl = rf & (nz < 0); t3[fl] = t3[fl][:, [0, 2, 1]]
    pos = np.zeros((len(V), 4), "i2"); q3 = np.c_[(V[:, 0]-x0-2000)*8, (V[:, 2]-zb)*32, (y0+2000-V[:, 1])*8]           # relative to the tile CENTRE: +/-4096 m of range, so overhanging sheds cannot wrap
    assert np.abs(q3).max() < 32767, name; pos[:, :3] = np.round(q3)
    n_ = lvb.pack("B_"+name, dict(x=x0-E0+2000, z=-(y0+2000-N0), zb=zb, ids=b.osm_id.tolist(), names=names, n=n), {"p": pos.ravel(), "uv": np.clip(np.round(UV*16), 0, 65535).astype("u2").ravel(), "c": C.ravel(), "i": t3.ravel(), "t0": np.array(tri0, "u4"), "h": np.round(np.array(H)*100).astype("u2"), "s": np.array(S, "u1")}, f"{TILES}/B_{name}.js")
    np.savez_compressed(f"{CACHE}/bh/{name}.npz", oid=b.osm_id.values.astype(str), h=np.array(H), s=np.array(S), cnt=cnt, frac=frac)
    return name, n_, np.bincount(S, minlength=7), len(t3), step
if __name__ == "__main__":
    os.makedirs(f"{CACHE}/bh", exist_ok=True); t = time.time(); b = load(); print(len(b), b.fp.value_counts().to_dict(), round(time.time()-t), "s", flush=True)
    only = [a for a in sys.argv[1:] if a.startswith("L1")]; T.dem10(); T.dem1()
    J = [(tx, ty, d) for (tx, ty), d in b.groupby(["tx", "ty"]) if not only or tid(1, XMIN+tx*4000, YMIN+ty*4000) in only]; J.sort(key=lambda j: -len(j[2]))
    with cf.ProcessPoolExecutor(8) as ex: R = list(ex.map(job, J))
    s = sum(np.array(r[2]) for r in R if len(r[2])); print("tiles", len(R), "MB", sum(r[1] for r in R)/1e6, "Mtri", sum(r[3] for r in R)/1e6, "by source", s.tolist(), "stepped", sum(r[4] for r in R), round(time.time()-t), "s")
