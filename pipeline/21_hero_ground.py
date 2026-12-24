"""Measured street surface: curb lines from lidar reflectance, road and sidewalk heights from bare-earth returns, paint from bright returns. -> .cache/hero_ground.npz, viewer/tiles/H_ground.js"""
import time, mapbox_earcut as ec, io
from PIL import Image; from rasterio.features import rasterize, shapes; from rasterio.transform import from_origin; import lvb, terrain as T
from hero_lib import *
t0 = time.time(); R = .2; W, H = int((X1-X0)/R), int((Y1-Y0)/R); A = strip(); x = A[:, 0]-E0; y = A[:, 1]-N0; z = A[:, 2]; c = A[:, 3]; I = A[:, 6]
k = ((Y1-y)/R).astype(int).clip(0, H-1)*W+((x-X0)/R).astype(int).clip(0, W-1); inb = (x > X0) & (x < X1) & (y > Y0) & (y < Y1); g = inb & (c == 2)
def ras(m, v, s, big=None):
    n = np.bincount(k[m], minlength=W*H).reshape(H, W).astype("f4"); q = np.bincount(k[m], v[m], W*H).reshape(H, W).astype("f4"); a = nd.gaussian_filter(q, s); b = nd.gaussian_filter(n, s); return np.where(b > 1e-3, a/np.maximum(b, 1e-6), np.nan), n
tr = from_origin(X0, Y1, R, R); Iv, n = ras(g, I, .9); bad = ~np.isfinite(Iv); idx = nd.distance_transform_edt(bad, return_distances=False, return_indices=True); Iv = Iv[tuple(idx)]
l = gpd.read_parquet(f"{CACHE}/osm_lines.parquet").cx[E0+X0-60:E0+X1+60, N0+Y0-60:N0+Y1+60]; l = l[l.highway.notna()]; l["geometry"] = l.geometry.translate(-E0, -N0)
HW = dict(primary=9.5, secondary=9, tertiary=8.5, residential=8.5, unclassified=7.5, primary_link=8, secondary_link=8, service=3.6)
sv = l[(l.highway != "service") | l.service.isin(["alley"]) if "service" in l else l.highway.notna()]; Z = [(q.buffer(HW[h]), 1) for q, h in zip(sv.geometry, sv.highway) if h in HW]
reach = rasterize(Z, (H, W), transform=tr, dtype="u1") > 0; B = bldg(); bm = rasterize([(q, 1) for q in B.geometry], (H, W), transform=tr, dtype="u1") > 0
dark = nd.gaussian_filter(Iv, 1.2) < 35500; disk = lambda r: np.hypot(*np.ogrid[-r:r+1, -r:r+1]) <= r
def close(m, r): return nd.distance_transform_edt(nd.distance_transform_edt(~m) < r) >= r
def opn(m, r): return nd.distance_transform_edt(~(nd.distance_transform_edt(m) >= r)) < r
gap = nd.distance_transform_edt(n == 0)*R > .6; HC = dict(primary=4.6, secondary=5, tertiary=4.5, residential=4.2, unclassified=3.5, primary_link=3, secondary_link=3, service=1.8)
core = rasterize([(q.buffer(HC[h]), 1) for q, h in zip(sv.geometry, sv.highway) if h in HC], (H, W), transform=tr, dtype="u1") > 0      # survey holes only count as road next to the mapped centreline
m1 = inb & (c == 1); zf = np.where(np.isfinite(ras(g, z-105., 25)[0]), ras(g, z-105., 25)[0], 6)+105; hh = z-zf.ravel()[np.where(inb, k, 0)]; q = m1 & (hh > .35) & (hh < 2.4); veh = nd.binary_closing(np.bincount(k[q], minlength=W*H).reshape(H, W) > 0, iterations=2); veh = opn(veh, 3)            # parked and moving vehicles hide the asphalt under them: they mark road, not sidewalk
nb = ~nd.binary_dilation(bm, iterations=2); road = ((dark & ~gap) | (core & gap) | veh) & reach & nb; conf = np.where(gap & ~veh, .12, 1.).astype("f4")*nb+.02
# majority filter along the direction of the nearest street: true curbs run with the street, survey noise does not
segs = [(np.asarray(q.coords), HW[h]) for q, h in zip(sv.geometry, sv.highway) if h in HW and q.geom_type == "LineString"]; NB = 24; lab = rasterize([(shapely.LineString(cc[i:i+2]).buffer(w), int(np.floor((np.arctan2(*(cc[i+1]-cc[i])[::-1]) % np.pi)/np.pi*NB)) % NB+1) for cc, w in segs for i in range(len(cc)-1)], (H, W), transform=tr, dtype="u1")
from scipy.signal import fftconvolve
for it in range(2):
    f = road.astype("f4")*conf; out = f/np.maximum(conf, 1e-3)
    for b_ in np.unique(lab[lab > 0]):
        t = (b_-.5)*np.pi/NB; K = np.zeros((45, 45), "f4"); r = np.linspace(-22, 22, 90); K[np.round(22-r*np.sin(t)).astype(int), np.round(22+r*np.cos(t)).astype(int)] = 1; o = lab == b_; out[o] = (fftconvolve(f, K, "same")/np.maximum(fftconvolve(conf, K, "same"), 1e-3))[o]
    road = (out > .5) & reach & ~bm
road = opn(close(road, 6), 6); lb, nn = nd.label(road); sz = np.bincount(lb.ravel()); road = np.isin(lb, 1+np.flatnonzero(sz[1:]*R*R > 150)); hl, nn = nd.label(~road); sz = np.bincount(hl.ravel()); road |= np.isin(hl, 1+np.flatnonzero(sz[1:]*R*R < 12))
sm = nd.gaussian_filter(road.astype("f4"), 3) > .5
RP = shapely.union_all([shapely.geometry.shape(s) for s, v in shapes(sm.astype("u1"), mask=sm, transform=tr)]); RP = shapely.simplify(RP, .28); RP = shapely.make_valid(RP)
hc = json.load(open(f"{ROOT}/data/manual/hamilton_curbs.json")); W2 = np.array(hc["west"])/np.hypot(*hc["west"]); N2 = np.array([W2[1], -W2[0]]); N2 = N2 if N2[1] > 0 else -N2; O2 = np.array(hc["origin"])-[E0, N0]
xy = lambda q: O2+np.asarray(q, float)[:, :1]*W2+np.asarray(q, float)[:, 1:]*N2
for b_ in hc["blocks"]:
    n_, s_ = b_["north"], b_["south"]; full = shapely.make_valid(shapely.Polygon(xy(n_+s_[::-1]))); lo, hi = min(q[0] for q in n_+s_), max(q[0] for q in n_+s_); strip_ = shapely.Polygon(xy([[lo, 9], [hi, 9], [hi, -9], [lo, -9]])); RP = shapely.union(shapely.difference(RP, strip_), full)
for a_, b_, c_, d_ in hc["alleys"]: RP = shapely.union(RP, shapely.Polygon(xy([[a_, c_], [b_, c_], [b_, d_], [a_, d_]])))
RP = RP.buffer(.05).buffer(-.05); RP = shapely.union_all([q for q in shapely.get_parts(RP) if q.geom_type == "Polygon" and q.area > 60]); RP = shapely.set_precision(shapely.make_valid(RP, method="structure"), .01)
CS = json.load(open(f"{ROOT}/data/manual/center_square.json")); mw = CS["monument"]; mc = np.array(mw["axis"]); isl = [shapely.Polygon(q["ring"]) for q in CS["islands"]]; isl[1] = isl[1].union(shapely.Polygon([mc+(a*W2+b*N2)*mw["platform_half_width_m"] for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))])).buffer(.8).buffer(-.8)
RP = RP.union(shapely.union_all([shapely.Polygon(q) for q in CS["road_add"]])).difference(shapely.union_all([q.buffer(.4).buffer(-.4) for q in isl])); RP = shapely.union_all([q for q in shapely.get_parts(RP) if q.geom_type == "Polygon" and q.area > 60]); RP = shapely.set_precision(shapely.make_valid(RP, method="structure"), .01)
in_r = rasterize([(RP, 1)], (H, W), transform=tr, dtype="u1") > 0; Er = nd.binary_erosion(in_r, iterations=2); Es = nd.binary_erosion(~in_r, iterations=2); ff = np.zeros(len(k), bool)
def surf(mask):
    m = g & mask.ravel()[k]; out = None
    for s in (2.5, 6, 18, 60):
        v, _ = ras(m, z-105., s); out = v if out is None else np.where(np.isfinite(out), out, v)
    return np.where(np.isfinite(out), out, np.nanmedian(out))+105.
zr, zs = surf(Er), surf(Es); Gr, Gs = Grid(zr, X0, Y1, R), Grid(zs, X0, Y1, R)
# paint: bright compact blobs on asphalt, replaced by their best-fit rectangles
Ip, _ = ras(g, I, .7); Ip = np.where(np.isfinite(Ip), Ip, Iv); med = nd.median_filter(nd.zoom(Iv, .25, order=1), 25); med = np.kron(med, np.ones((4, 4)))[:H, :W]; med = np.pad(med, ((0, H-med.shape[0]), (0, W-med.shape[1])), mode="edge"); ir = nd.binary_erosion(in_r, iterations=2)
pm = ir & (Ip > np.minimum(med, 33000)+8500); lb, nn = nd.label(pm); marks = []; gapp = gap
for j, s in enumerate(nd.find_objects(lb)):
    a = lb[s] == j+1
    if a.sum() < 9: continue
    p = shapely.union_all(shapely.box(*(np.array([X0, Y1, X0, Y1])+R*np.stack([np.nonzero(a)[1]+s[1].start, -(np.nonzero(a)[0]+s[0].start)-1, np.nonzero(a)[1]+s[1].start+1, -(np.nonzero(a)[0]+s[0].start)], 1)).T)); q = p.minimum_rotated_rectangle
    if q.geom_type != "Polygon": continue
    cc = np.asarray(q.exterior.coords)[:4]; d = np.hypot(*(cc[1]-cc[0])), np.hypot(*(cc[2]-cc[1])); fill = p.area/q.area
    if fill > .5 and .15 < min(d) < 1.6 and max(d) < 16 and max(d)/min(d) > 1.6:
        u = (cc[1]-cc[0])/d[0]; w = (cc[2]-cc[1])/d[1]; m = cc.mean(0); hw = [max(v-.12, .12)/2 for v in d]; hw[int(d[1] < d[0])] = max(hw[int(d[1] < d[0])], .06); marks.append((np.array([m-u*hw[0]-w*hw[1], m+u*hw[0]-w*hw[1], m+u*hw[0]+w*hw[1], m-u*hw[0]+w*hw[1]]), min(d), max(d)))
M = Mesh(); rect = shapely.box(X0, Y0, X1, Y1); UNDER = Front().zone(-.6, 2.5); foot = shapely.union_all(B.geometry.buffer(-.25).values).difference(UNDER); SW = shapely.set_precision(rect.difference(RP).difference(foot), .01); C = 3.
def drape(poly, G, mat, col):
    gx = np.arange(X0, X1, C); gy = np.arange(Y0, Y1, C); cells = shapely.box(*[v.ravel() for v in np.meshgrid(gx, gy)], *[v.ravel() for v in np.meshgrid(gx+C, gy+C)]); shapely.prepare(poly); cells = cells[shapely.intersects(poly, cells)]; q = shapely.intersection(poly, cells); P, I_, n_ = [], [], 0
    for p in shapely.get_parts(q):
        if p.geom_type != "Polygon" or p.area < 1e-4: continue
        rs = [np.asarray(r.coords)[:-1] for r in [p.exterior, *p.interiors]]; co = np.concatenate(rs); t = ec.triangulate_float64(co, np.cumsum([len(r) for r in rs]).astype("u4")).reshape(-1, 3).astype(int); a, b, d = co[t[:, 0]], co[t[:, 1]], co[t[:, 2]]; f = (b[:, 0]-a[:, 0])*(d[:, 1]-a[:, 1])-(b[:, 1]-a[:, 1])*(d[:, 0]-a[:, 0]) < 0; t[f] = t[f][:, [0, 2, 1]]; P.append(co); I_.append(t+n_); n_ += len(co)
    P = np.concatenate(P); h = G(P[:, 0], P[:, 1]); e = .6; nx = (G(P[:, 0]-e, P[:, 1])-G(P[:, 0]+e, P[:, 1]))/(2*e); ny = (G(P[:, 0], P[:, 1]-e)-G(P[:, 0], P[:, 1]+e))/(2*e); N = np.c_[nx, np.ones(len(P)), -ny]; N /= np.linalg.norm(N, axis=1)[:, None]; M.add(np.c_[P[:, 0], h, -P[:, 1]], N, P, col, mat, "measured", np.concatenate(I_))
drape(RP, Gr, "asphalt", (62, 62, 64)); drape(SW, Gs, "walk", (168, 164, 154)); ch = []
for ring in [r for p in shapely.get_parts(RP) for r in [p.exterior, *p.interiors]]:       # curb faces, only where the survey shows a real step
    s = np.asarray(shapely.segmentize(ring, 1.5).coords); s = s if len(s) else s; a, b = s[:-1], s[1:]; inner = ~shapely.is_ccw(ring) if ring in () else None
    zra, zrb, za, zb = Gr(*a.T), Gr(*b.T), Gs(*a.T), Gs(*b.T)
    for i in range(len(a)):
        h = (za[i]-zra[i]+zb[i]-zrb[i])/2; mid = (a[i]+b[i])/2; d = b[i]-a[i]; L = np.hypot(*d); nr = np.array([-d[1], d[0]])/max(L, 1e-6)
        if L < .02 or not rect.buffer(-.3).contains(shapely.Point(mid)): continue
        s1 = 1 if RP.contains(shapely.Point(mid+nr*.08)) else -1; ch.append((h, L)); P = [(a[i][0], zra[i]-.05, -a[i][1]), (b[i][0], zrb[i]-.05, -b[i][1]), (b[i][0], zb[i], -b[i][1]), (a[i][0], za[i], -a[i][1])]
        if s1 < 0: P = [P[1], P[0], P[3], P[2]]
        M.quad(*P, (176, 173, 166), "curb", "measured")
        w = nr*s1*.24; T_ = [(a[i][0], zra[i]+.005, -a[i][1]), (b[i][0], zrb[i]+.005, -b[i][1]), (b[i][0]+w[0], zrb[i]+.005, -(b[i][1]+w[1])), (a[i][0]+w[0], zra[i]+.005, -(a[i][1]+w[1]))]; M.quad(*(T_ if s1 < 0 else [T_[1], T_[0], T_[3], T_[2]]), (58, 55, 50), "curb", "inferred")       # grit that collects in the gutter
        w = nr*s1*-.16; T_ = [np.array([a[i][0], za[i]+.006, -a[i][1]]), np.array([b[i][0], zb[i]+.006, -b[i][1]]), np.array([b[i][0]+w[0], zb[i]+.006, -(b[i][1]+w[1])]), np.array([a[i][0]+w[0], za[i]+.006, -(a[i][1]+w[1])])]
        if s1 > 0: T_ = [T_[1], T_[0], T_[3], T_[2]]
        M.quad(*T_, (178, 175, 168), "curb", "measured")
for q, _, _ in marks:
    if not RP.buffer(.1).contains(shapely.Polygon(q)): continue
    q = q if shapely.is_ccw(shapely.LinearRing(q)) else q[::-1]; h = Gr(*q.T)+.012; n_ = max(1, int(np.hypot(*(q[1]-q[0]))/3)); M.quad(*[(p[0], v, -p[1]) for p, v in zip(q, h)], (226, 225, 218), "mark", "measured")
tx = np.dstack([np.clip((nd.gaussian_filter(Iv, .5)-12000)/45000, 0, 1)*255]*1).squeeze().astype("u1"); b = io.BytesIO(); Image.fromarray(tx).save(b, "JPEG", quality=88)
wq = np.where(in_r, 1, 0).astype("u1"); PL = [shapely.Polygon(xy(q)) for q in hc["planters"]]; block = rasterize([(q, 1) for q in [foot.buffer(.3), *PL, shapely.Polygon([mc+(a*W2+b*N2)*3.2 for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))])]], (H, W), transform=tr, dtype="u1"); wq[block > 0] = 2; wk = wq[1::3, 1::3]; np.save(f"{CACHE}/hero_walk.npy", wk)
gs = 1.; zz = np.where(in_r, zr, zs)[2::5, 2::5].astype("f4"); a = M.arrays(); a["gh"] = zz.ravel(); a["wk"] = wk.ravel().copy()
sz = lvb.pack("H_ground", dict(parts=[part("hero", "Street surface", "ground")], walk=dict(x=X0, z=-Y1, n=wk.shape[1], m=wk.shape[0], s=R*3), grid=dict(gx=X0+.5, gz=-(Y1-.5), gn=zz.shape[1], gm=zz.shape[0], gs=1.)), a, f"{TILES}/H_ground.js", {"refl": b.getvalue()})
np.savez_compressed(f"{CACHE}/hero_ground.npz", zr=zr, zs=zs, in_r=in_r, I=Iv.astype("f4"), bm=bm); np.savez(f"{CACHE}/hero_marks.npz", q=np.array([m[0] for m in marks]), d=np.array([m[1:] for m in marks])); open(f"{CACHE}/hero_road.wkb", "wb").write(shapely.to_wkb(RP))
ch = np.array(ch); print("tris", len(a["i"])//3, "marks", len(marks), "MB", round(sz/1e6, 1), "road m2", round(RP.area), "curb m", round(ch[:, 1].sum()), "curb height pct 10/50/90 cm", np.round(np.percentile(ch[:, 0], [10, 50, 90])*100, 1), round(time.time()-t0), "s")
from PIL import ImageDraw
im = Image.fromarray(np.clip((Iv-14000)/42000*255, 0, 255).astype("u1")).convert("RGB"); d = ImageDraw.Draw(im); f = lambda a: [((p[0]-X0)/R, (Y1-p[1])/R) for p in a]
for p in shapely.get_parts(RP):
    for r in [p.exterior, *p.interiors]: d.line(f(r.coords), fill=(0, 200, 255), width=2)
for q, _, _ in marks: d.polygon(f(q), outline=(255, 60, 60))
im.crop((300, 550, 2700, 1950)).save(f"{CACHE}/v/ground.png")
