"""Reusable exports. Each job writes one file under 20 MB. python 40_export_glb.py [job ...]"""
import sys, io, json, csv, numpy as np, importlib, concurrent.futures as cf, time, glob
from PIL import Image; from lvconfig import *; from glb import GLB, lin16; import terrain as T
from pyproj import Transformer
C = importlib.import_module("30_check_tiles"); OUT = f"{ROOT}/exports"
SRC = {1: "lidar 2019", 2: "lidar 2019, sparse returns", 3: "OSM height tag", 4: "OSM levels x 3.2 m", 5: "inferred", 6: "lidar 2024"}
A_T = "USGS 3DEP elevation, USDA NAIP 2022 imagery, public domain"; A_B = "(c) OpenStreetMap contributors, Microsoft, Esri Community Maps contributors, via Overture Maps Foundation, ODbL; heights from USGS lidar, public domain"
# material id -> name, fixed colour or None for vertex colour, roughness, metalness
MAT = {0: ("Paint", None, .7, 0), 1: ("Brick", None, .9, 0), 2: ("Precast", None, .82, 0), 3: ("Glass", (.045, .06, .075), .06, 0), 4: ("Asphalt", (.057, .055, .052), .86, 0), 5: ("Sidewalk", (.30, .285, .255), .88, 0), 6: ("Metal", None, .38, .35), 7: ("Road marking", None, .7, 0), 8: ("Soil", None, .95, 0), 9: ("Roof", None, .85, 0), 10: ("Stone", None, .8, 0), 11: ("Curb", None, .85, 0), 12: ("Paver", None, .85, 0), 13: ("Leaf", None, .75, 0), 14: ("Bark", None, .95, 0), 15: ("Lamp glass", None, .4, 0)}
def split(g, p, n, c, e, idx, double=False):
    """One primitive per material; only the vertices it uses."""
    t = idx.reshape(-1, 3); m = c[t[:, 0], 3]; out = []
    for k in np.unique(m):
        u, inv = np.unique(t[m == k], return_inverse=True); nm, col, r, mt = MAT[int(k)]; M = g.mat(nm+(" two sided" if double else ""), (*col, 1) if col else (1, 1, 1, 1), r, mt, double=double, emissive=(.6, .55, .45) if k == 15 else None)
        q = n[u, :3].astype("f4"); l = np.linalg.norm(q, axis=1, keepdims=True); bad = l[:, 0] < 1e-3; q = q/np.maximum(l, 1e-6); q[bad] = (0, 1, 0)
        out.append(g.prim(p[u], inv.ravel(), M, q, None, None if col else lin16(c[u, :3]), dict(_EVIDENCE=e[u])))
    return out
def tex_mosaic(x0, y0, x1, y1, w, lv):
    s = SIZES[lv]; h = round(w*(y1-y0)/(x1-x0)); im = Image.new("RGB", (w, h), (92, 96, 84)); k = w/(x1-x0)
    for x in range(int(x0//s*s), x1, s):
        for y in range(int(y0//s*s), y1, s):
            f = f"{TILES}/T_{tid(lv, x, y)}.js"
            if not os.path.exists(f): continue
            raw = C.gzip.decompress(C.base64.b64decode((lambda q: q[q.index('","')+3:-2])(open(f).read()))); n = int.from_bytes(raw[:4], "little"); b = json.loads(raw[4:4+n])["b"]; o = 4+n
            a, m = [Image.open(io.BytesIO(raw[o+b[q][0]:o+b[q][0]+b[q][1]])).convert("RGB") for q in ("img", "mask")]; z = max(1, round(s*k)); a = np.asarray(a.resize((z, z), 1), "f4"); m = np.asarray(m.resize((z, z), 1), "f4")/255
            a = a*(1-.75*m[..., :1])+np.array([44, 62, 70])*.75*m[..., :1]; im.paste(Image.fromarray(a.astype("u1")), (round((x-x0)*k), round((y1-y-s)*k)))
    b = io.BytesIO(); im.save(b, "JPEG", quality=88); return b.getvalue()
def terrain(name, x0, y0, x1, y1, st, w, lv, best):
    g = GLB(name.replace("_", " "), f"Bare earth, {st} m posts, no vertical exaggeration. Imagery tinted where water is mapped.", A_T+". Water areas (c) OpenStreetMap contributors, ODbL"); X, Y = np.meshgrid(np.arange(x0, x1+1, st, float), np.arange(y1, y0-1, -st, float)); Z = (T.zbest if best else T.z10)(X, Y)
    H, W = Z.shape; gy, gx = np.gradient(Z, st); n = np.dstack([-gx, np.ones_like(Z), -gy]); n /= np.linalg.norm(n, axis=2, keepdims=True); i = np.arange(H*W).reshape(H, W); a, b, c, d = i[:-1, :-1], i[:-1, 1:], i[1:, :-1], i[1:, 1:]; f = np.stack([a, c, b, b, c, d], -1).ravel(); cx, cy = (x0+x1)/2, (y0+y1)/2
    p = np.c_[(X-cx).ravel(), Z.ravel(), (cy-Y).ravel()]; uv = np.c_[((X-x0)/(x1-x0)).ravel(), ((y1-Y)/(y1-y0)).ravel()]; m = g.mat("Aerial imagery 2022", rough=.95, tex=tex_mosaic(x0, y0, x1, y1, w, lv))
    N = np.round(n.reshape(-1, 3)*127).astype("i1"); pr = g.prim(p, f, m, None, uv); pr["attributes"]["NORMAL"] = g.acc(N, norm=True); g.j["extensionsUsed"] = g.j["extensionsRequired"] = ["KHR_mesh_quantization"]
    g.node(name, g.mesh(name, [pr]), translation=[cx-E0, 0, N0-cy]); return g.save(f"{OUT}/{name}.glb")
def region(): return terrain("lehigh_valley_terrain", XMIN, YMIN, XMAX, YMAX, 125, 4096, 0, 0)
def corridor(): return terrain("allentown_bethlehem_terrain", 456000, 4492000, 472000, 4500000, 25, 4096, 1, 1)
def easton(): return terrain("easton_terrain", 480000, 4500000, 484000, 4508000, 20, 2048, 1, 1)
PAL = {0: (186, 180, 168), 1: (142, 78, 62), 2: (196, 190, 178)}
def buildings(name, tiles_, cx, cy, rad, drop=()):
    """One named node per building: id, name, height and height source travel in extras."""
    g = GLB(name.replace("_", " "), "Massing on real footprints. Each node is one building named by its source ID. Height source is in extras; wall colour is neutral on purpose.", A_B); W = g.mat("Wall", (.52, .49, .44, 1), .85); R = g.mat("Roof", (.30, .30, .30, 1), .9); root = g.node(name, translation=[cx-E0, 0, N0-cy]); cnt = 0
    for t in tiles_:
        m, a = C.unpack(f"{TILES}/B_{t}.js"); p = a["p"].reshape(-1, 4)[:, :3]*np.array([1/8, 1/32, 1/8])+np.array([m["x"], m["zb"], m["z"]]); t0 = np.r_[a["t0"], len(a["i"])]
        for k, bid in enumerate(m["ids"]):
            f = a["i"][t0[k]:t0[k+1]]
            if bid in drop or not len(f): continue
            q = p[f[0]]
            if abs(q[0]+E0-cx) > rad or abs(N0-q[2]-cy) > rad: continue
            tri = p[f].reshape(-1, 3, 3); fn = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]); l = np.linalg.norm(fn, axis=1); ok = l > 1e-6; f = f.reshape(-1, 3)[ok]; up = np.abs(fn[ok, 1])/l[ok] > .35; pr = []
            for sel, M in ((~up, W), (up, R)):
                if sel.any(): u, inv = np.unique(f[sel], return_inverse=True); pr.append(g.prim(p[u]-np.array([cx-E0, 0, N0-cy]), inv.ravel(), M))
            if not pr: continue
            s = int(a["s"][k]); nm = m["names"].get(str(k), ""); g.node(bid, g.mesh(bid, pr), root, dict(id=bid, name=nm, height_m=round(float(tri[..., 1].max()-tri[..., 1].min()), 2), height_source=SRC[s], measured=s in (1, 2, 6))); cnt += 1
    return g.save(f"{OUT}/{name}.glb"), cnt
hid = lambda: set(json.load(open(f"{CACHE}/hero_ids.json")))
def b_downtown(): return buildings("allentown_downtown_buildings", ["L1_456_4492", "L1_460_4492"], 460000, 4494500, 900)
def b_bethlehem(): return buildings("bethlehem_center_buildings", ["L1_464_4492", "L1_464_4496", "L1_468_4492", "L1_468_4496"], 468000, 4496000, 1100)
def b_easton(): return buildings("easton_center_buildings", ["L1_480_4500", "L1_480_4504"], 482500, 4504300, 1100)
def hb(side):
    m, a = C.unpack(f"{TILES}/H_buildings.js"); p = a["p"].reshape(-1, 3); n = a["n"].reshape(-1, 4); c = a["c"].reshape(-1, 4); e = a["e"]; I = m["info"]; st = [v[0] for v in I]+[len(a["i"])//3]; mid = np.median([p[a["i"][3*st[k]], 0] for k in range(len(I))]); nt = np.diff(st); order = sorted(range(len(I)), key=lambda k: p[a["i"][3*st[k]], 0]); cum = np.cumsum([nt[k] for k in order]); cut = np.searchsorted(cum, cum[-1]/2); K = sorted(order[:cut+1] if side == "west" else order[cut+1:])
    g = GLB(f"Hamilton Street buildings, {side} half", "Detailed facades on measured rooflines. _EVIDENCE per vertex: 4 mapped, 5 inferred, 6 measured, 7 guided by dated photographs. No logos, names or signs.", A_B+". Photographs used as reference only"); O = np.array([-75., 0, 1335.]); root = g.node(f"hamilton_buildings_{side}", translation=O.tolist())
    for k in K: _, bid, nm, h, fc = I[k]; g.node(bid, g.mesh(bid, split(g, p-O.astype("f4"), n, c, e, a["i"][3*st[k]:3*st[k+1]], double=True)), root, dict(id=bid, name=nm, height_m=h, height_source="lidar 2024", facade=fc))
    return g.save(f"{OUT}/hamilton_buildings_{side}.glb"), len(K)
def b_west(): return hb("west")
def b_east(): return hb("east")
def street():
    g = GLB("Hamilton Street ground and street objects", "Sidewalks, curbs, crossings, signals, lamps, trees, vehicles as surveyed in 2024 and the monument. _EVIDENCE per vertex: 4 mapped, 5 inferred, 6 measured, 7 photo guided.", "USGS lidar 2024, public domain; (c) OpenStreetMap contributors, ODbL; see provenance"); O = np.array([-75., 0, 1335.], "f4"); root = g.node("hamilton_street", translation=O.tolist())
    for nm in ("H_ground", "H_street"):
        m, a = C.unpack(f"{TILES}/{nm}.js")
        for q in m["parts"]:
            k = {x[0]: x[1] for x in q["attrs"]}; inst = q.get("inst"); p = a[k["position"]].reshape(-1, 3); me = g.mesh(q["name"], split(g, p if inst else p-O, a[k["normal"]].reshape(-1, 4), a[k["col"]].reshape(-1, 4), a[k["ev"]], a[q["index"]], double=q["mat"] == "hero2")); ex = dict(layer=q.get("layer", ""))
            if not inst: g.node(q["name"], me, root, ex); continue
            par = g.node(q["name"], None, root, ex)
            for j, M in enumerate(a[inst].reshape(-1, 16)): M = M.astype(float).copy(); M[12:15] -= O; g.node(f"{q['name']} {j+1}", me, par, matrix=[round(float(v), 5) for v in M])
    return g.save(f"{OUT}/hamilton_street.glb")
def bridges():
    z = np.load(f"{CACHE}/bridges.npz"); p, c, i = z["p"].reshape(-1, 3), z["c"].reshape(-1, 4), z["i"].reshape(-1, 3); g = GLB("Lehigh Valley bridges", f"{len(json.load(open(DATA+'/bridges.json')))} bridges on mapped centrelines. _EVIDENCE 6 = measured by lidar, 5 = inferred, 7 = guided by dated photographs. Piers, parapets and default widths are inferred except on the Eighth Street Bridge. Details per bridge in data/bridges.json.", "(c) OpenStreetMap contributors, ODbL; USGS lidar 2019, public domain"); M = g.mat("Concrete", rough=.88); q = c[i[:, 0], 3]
    for v, nm in ((1, "Bridges with measured decks"), (5, "Inferred decks and parts"), (6, "Eighth Street Bridge, measured parts"), (7, "Eighth Street Bridge, photo guided parts")):
        f = i[q == v]
        if len(f): u, inv = np.unique(f, return_inverse=True); g.node(nm, g.mesh(nm, [g.prim(p[u], inv.ravel(), M, None, None, lin16(c[u, :3]), dict(_EVIDENCE=np.full(len(u), 6 if v == 1 else v, "u1")))]))
    return g.save(f"{OUT}/lehigh_valley_bridges.glb"), np.unique(q).tolist()
def trees(names=dict(TR="allentown", TR_beth="bethlehem", TR_easton="easton")):
    """One table per city. survey = year of the lidar that measured the tree position and height."""
    out = {}
    for t_, city in names.items():
        m, a = C.unpack(f"{TILES}/{t_}.js"); t = a["t"].reshape(-1, 5); E, N = t[:, 0].astype(float)+E0, N0-t[:, 2].astype(float); lo, la = Transformer.from_crs(CRS, "EPSG:4326", always_xy=True).transform(E, N); f_ = f"{OUT}/{city}_trees.csv"
        with open(f_, "w", newline="") as f: w = csv.writer(f); w.writerow(["easting", "northing", "ground_m", "height_m", "crown_radius_m_estimated", "longitude", "latitude"]); w.writerows([f"{v[0]:.2f}", f"{v[1]:.2f}", f"{v[2]:.2f}", f"{v[3]:.2f}", f"{v[4]:.2f}", f"{v[5]:.7f}", f"{v[6]:.7f}"] for v in zip(E, N, t[:, 1], t[:, 3], t[:, 4], lo, la))
        out[city] = (len(t), os.path.getsize(f_))
    return out
JOBS = ["region", "corridor", "easton", "b_downtown", "b_bethlehem", "b_easton", "b_west", "b_east", "street", "bridges", "trees"]
def run(j): t = time.time(); return j, globals()[j](), round(time.time()-t, 1)
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with cf.ProcessPoolExecutor(4) as ex:
        for r in ex.map(run, sys.argv[1:] or JOBS): print(*r, flush=True)
