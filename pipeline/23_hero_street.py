"""Street objects for the Hamilton Street detail area.
MEASURED positions and sizes (2024 lidar): trees, poles, vehicles, monument profile, banner pylon. MAPPED (OSM): hydrants, benches, bollards, flagpoles, planters traced from lidar.
INFERRED: tree species look, lamp style (photo-guided), vehicle body shapes and colours, tactile pads. No lettering, logos or people."""
import time, zlib, lvb; from rasterio.features import rasterize; from rasterio.transform import from_origin
from hero_lib import *
t0 = time.time(); g = np.load(f"{CACHE}/hero_ground.npz"); Z = Grid(np.where(g["in_r"], g["zr"], g["zs"]), X0, Y1, .2); Zs = Grid(g["zs"], X0, Y1, .2); ROAD = shapely.from_wkb(open(f"{CACHE}/hero_road.wkb", "rb").read()); shapely.prepare(ROAD)
A = strip(); x = A[:, 0]-E0; y = A[:, 1]-N0; c = A[:, 3]; m = (x > X0+2) & (x < X1-2) & (y > Y0+2) & (y < Y1-2); x, y, c, z = x[m], y[m], c[m], A[:, 2][m]; h = z-Z(x, y); B = bldg(); FOOT = shapely.union_all(B.geometry.values); shapely.prepare(FOOT); FB = FOOT.buffer(.6); shapely.prepare(FB); rng = np.random.default_rng(7)
R = .25; W, H = int((X1-X0)/R), int((Y1-Y0)/R); key = lambda q: ((Y1-y[q])/R).astype(int)*W+((x[q]-X0)/R).astype(int); XY = lambda i, j: (X0+(j+.5)*R, Y1-(i+.5)*R); disk = lambda r: np.hypot(*np.ogrid[-r:r+1, -r:r+1]) <= r
bm = rasterize([(FOOT, 1)], (H, W), transform=from_origin(X0, Y1, R, R), dtype="u1") > 0; PARTS = []; ARR = {}; STAT = {}; OBJ = []
def M4(x_, y_, z_, sx, sy, sz, yaw=0.):            # column-major, scene axes X=E, Y=up, Z=-N; yaw anticlockwise from east
    a, b = np.cos(yaw), np.sin(yaw); return [a*sx, 0, -b*sx, 0, 0, sy, 0, 0, b*sz, 0, a*sz, 0, x_, z_, -y_, 1]
def emit(name, mesh, T=None, layer="street", mat="hero", col=None, cast=1):
    a = mesh.arrays(); k = f"{name}_"; ARR.update({k+q: v for q, v in a.items()}); kw = {}
    if T is not None: ARR[k+"T"] = np.asarray(T, "f4").ravel(); kw["inst"] = k+"T"
    if col is not None: ARR[k+"K"] = np.asarray(col, "f4").ravel(); kw["instColor"] = k+"K"
    PARTS.append(part(mat, name.replace("_", " ").capitalize(), layer, k, cast=cast, **kw)); STAT[name] = (len(a["i"])//3, 1 if T is None else len(T))
# ---------- trees
v = np.isin(c, (3, 4, 5)) & (h > 2) & (h < 28); ch = np.zeros(W*H, "f4"); np.maximum.at(ch, key(v), h[v]); ch = ch.reshape(H, W)*(~nd.binary_dilation(bm, iterations=1)); vm = nd.binary_opening(nd.binary_closing(ch > 0, disk(2)), disk(3)); ch = nd.grey_closing(ch, 5)*vm; sm = nd.gaussian_filter(ch, 1.6); lb, n = nd.label(vm); tr = []
pk = (sm == nd.maximum_filter(sm, footprint=disk(7))) & vm & (sm > 1.6); pi, pj = np.nonzero(pk); keep = []
for a in np.argsort(-sm[pi, pj]):
    r0 = np.clip(.28*sm[pi[a], pj[a]], 1.3, 4.)/R
    if all(np.hypot(pi[a]-pi[b], pj[a]-pj[b]) > r0 for b in keep): keep.append(a)
mk = np.zeros((H, W), int); mk[pi[keep], pj[keep]] = np.arange(1, len(keep)+1); idx = nd.distance_transform_edt(mk == 0, return_distances=False, return_indices=True); own = mk[tuple(idx)]*vm; ar = np.bincount(own.ravel(), minlength=len(keep)+1)[1:]*R*R; cen = nd.center_of_mass(vm, own, np.arange(1, len(keep)+1)); top = nd.maximum(ch, own, np.arange(1, len(keep)+1))
for (i, j), a, t in zip(cen, ar, top):
    X, Y = XY(i-.5, j-.5); r = float(np.sqrt(a/np.pi)*1.08)
    if a > 1.8 and t > 2.6 and not ROAD.buffer(-1.2).contains(shapely.Point(X, Y)): tr.append((X, Y, max(r, .9), t))
def tree(seed, leaves, leaf, spread):
    q = np.random.default_rng(seed); T = Mesh(); bk = (92, 80, 68); T.tube((0, 0, 0), (0, .34, 0), .035, .026, bk, "bark", "inferred", 8); tips = []
    for i in range(9):
        a = i*2.4+q.random()*.5; r = .35+.4*q.random(); p0 = (0, .26+.09*q.random(), 0); p1 = np.array([np.cos(a)*r*.55, .5+.1*q.random(), np.sin(a)*r*.55]); p2 = np.array([np.cos(a)*r, .66+.24*q.random(), np.sin(a)*r]); T.tube(p0, p1, .015, .010, bk, "bark", "inferred", 5); T.tube(p1, p2, .010, .004, bk, "bark", "inferred", 4); tips += [p1*.6+p2*.4, p2]
    ce = []
    while len(ce) < 46:
        d = q.normal(size=3); d /= np.linalg.norm(d); rr = q.random()**.38; ce.append(d*[.86*rr, .33*rr, .86*rr]*np.array([1, 1.05 if d[1] > 0 else .95, 1])+[0, .645, 0])
    ce = np.array(ce); n = leaves; k = q.integers(0, len(ce), n); d = q.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; C = ce[k]+d*(q.random((n, 1))**.5)*np.array([.24, .115, .24]); C[:, 1] = np.clip(C[:, 1], .26, 1.); out = (C-[0, .56, 0])*[1, 2.4, 1]; out /= np.linalg.norm(out, axis=1)[:, None]
    a = q.normal(size=(n, 3)); a -= .3*out*(a*out).sum(1)[:, None]; a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(a, q.normal(size=(n, 3))); b /= np.linalg.norm(b, axis=1)[:, None]; s = leaf*(.7+.6*q.random((n, 1))); S = np.array([1, .5, 1]); P = np.stack([C-a*s*S, C+b*s*.62*S, C+a*s*S, C-b*s*.62*S], 1).reshape(-1, 3); N = np.repeat(out*.8+.2*a, 4, 0); N /= np.linalg.norm(N, axis=1)[:, None]; i = np.arange(n)[:, None]*4
    base = np.array([80, 98, 56])+(q.random((n, 1))-.5)*[20, 22, 14]+(C[:, 1:2]-.6)*[26, 30, 14]; T.add(P, N, None, np.repeat(np.clip(base, 0, 255), 4, 0).astype("u1"), "leaf", "inferred", np.c_[i, i+1, i+2, i, i+2, i+3]); return T
tr = np.array(tr); bins = [(0, 1.7, 7000, .031, 1), (1.7, 3.2, 11500, .0225, 1), (3.2, 99, 16000, .018, 1)]
for q, (a, b, nl, lf, sp) in enumerate(bins):
    s = tr[(tr[:, 2] >= a) & (tr[:, 2] < b)]
    if len(s): emit(f"trees_{q+1}", tree(20+q, nl, lf, sp), [M4(X, Y, Z(X, Y)-.05, r, t, r, rng.random()*6.28) for X, Y, r, t in s], "vegetation", "hero2", [[.86+.28*u, .9+.2*w, .8+.3*u] for u, w in rng.random((len(s), 2))])
OBJ += [dict(kind="tree", x=round(X+E0, 2), y=round(Y+N0, 2), crown_radius=round(r, 2), height=round(t, 2)) for X, Y, r, t in tr]
# ---------- vehicles
q = (c == 1) & (h > .3) & (h < 2.8); q[q] = ~shapely.contains_xy(FB, x[q], y[q]); cn = np.bincount(key(q), minlength=W*H).reshape(H, W); vm2 = nd.binary_opening(nd.binary_closing(cn > 0, iterations=2), disk(2)); lb, n = nd.label(vm2); hx = np.zeros(W*H, "f4"); np.maximum.at(hx, key(q), h[q]); hx = hx.reshape(H, W); cars = []; tall = np.zeros(W*H, "f4"); w_ = (c == 1); np.maximum.at(tall, key(w_), h[w_]); tall = tall.reshape(H, W)
for k_, sl in enumerate(nd.find_objects(lb)):
    a = lb[sl] == k_+1; ar_ = a.sum()*R*R
    if not 4 < ar_ < 19: continue
    ii, jj = np.nonzero(a); P = np.c_[X0+(jj+sl[1].start+.5)*R, Y1-(ii+sl[0].start+.5)*R]; q_ = shapely.MultiPoint(P).buffer(R/2).minimum_rotated_rectangle; cc = np.asarray(q_.exterior.coords)[:4]; e = cc[1]-cc[0], cc[2]-cc[1]; l = [np.hypot(*w) for w in e]; i_ = int(l[1] > l[0]); L_, Wd = l[i_], l[1-i_]; ht = float(np.percentile(hx[sl][a], 92))
    if 3.5 < L_ < 7. and 1.4 < Wd < 2.7 and 1.1 < ht < 2.6 and ar_/(L_*Wd) > .72 and not nd.binary_dilation(vm, iterations=1)[sl][a].mean() > .4: cars.append((*cc.mean(0), np.clip(L_, 4., 5.9), np.clip(Wd, 1.75, 2.05), np.clip(ht, 1.38, 2.0), np.arctan2(e[i_][1], e[i_][0])))
def car(kind):
    C = Mesh(); bd, gl, tr_ = (255, 255, 255), GLS, (18, 18, 19)
    prof = dict(sedan=[(-.5, .30, .62, .62), (-.485, .24, .70, .70), (-.36, .2, .74, .74), (-.24, .2, .755, .98), (-.02, .2, .745, 1.), (.10, .2, .735, .965), (.25, .2, .70, .70), (.45, .22, .57, .57), (.492, .26, .50, .50), (.5, .3, .42, .42)], suv=[(-.5, .32, .62, .62), (-.488, .26, .66, .76), (-.45, .22, .67, .955), (-.3, .2, .67, 1.), (0, .2, .665, 1.), (.12, .2, .66, .95), (.265, .2, .635, .635), (.45, .22, .56, .56), (.492, .26, .50, .50), (.5, .3, .44, .44)])[kind]
    def ring(p):
        X, lo, be, ro = p; nose = 1-.16*max(0, (abs(X)-.40)/.10)**2; w = .5*nose; up = ro > be+.03; wr = w*(.78 if up else .93); return [(lo, w*.90), (lo+.10, w), (be*.80, w), (be, w*.975), (ro-(.05 if up else 0), wr if up else w*.95), (ro, wr*.86 if up else w*.86)]
    rs = [(p[0], ring(p), p[3] > p[2]+.03) for p in prof]
    for (xa, a, ua), (xb, b, ub) in zip(rs[:-1], rs[1:]):
        for sd in (1, -1):
            for k in range(5):
                q = [(xa, a[k][0], a[k][1]*sd), (xb, b[k][0], b[k][1]*sd), (xb, b[k+1][0], b[k+1][1]*sd), (xa, a[k+1][0], a[k+1][1]*sd)]; q = q if sd > 0 else q[::-1]; gls = k == 3 and (ua or ub); C.quad(*q, gl if gls else bd, "glass" if gls else "metal", "inferred")
        q = [(xa, a[5][0], a[5][1]), (xb, b[5][0], b[5][1]), (xb, b[5][0], -b[5][1]), (xa, a[5][0], -a[5][1])]; gls = ua != ub; C.quad(*q, gl if gls else bd, "glass" if gls else "metal", "inferred")
    for xe, rr, f in ((prof[0][0], rs[0][1], 1), (prof[-1][0], rs[-1][1], -1)):
        q = [(xe, rr[0][0], -rr[0][1]), (xe, rr[0][0], rr[0][1]), (xe, rr[5][0], rr[5][1]), (xe, rr[5][0], -rr[5][1])]; C.quad(*(q if f > 0 else q[::-1]), bd, "metal", "inferred")
        for sd in (1, -1): C.box((xe-.004*f-(.008), .43, sd*.40-.07), (.016, 0, 0), (0, .10, 0), (0, 0, .14), (196, 30, 24) if f > 0 else (225, 228, 230), "paint", "inferred")
    for X in (-.31, .315):
        for sd in (1, -1):
            c0 = np.array([X, .215, sd*.485]); t = np.linspace(0, 2*np.pi, 19); rx, ry = .073, .215
            for t1, t2 in zip(t[:-1], t[1:]):
                p = lambda t_, r_, z_: (X+np.cos(t_)*rx*r_, .215+np.sin(t_)*ry*r_, z_)
                C.quad(p(t1, 1, sd*.36), p(t2, 1, sd*.36), p(t2, 1, sd*.505), p(t1, 1, sd*.505), tr_, "paint", "inferred"); f = (lambda *a_: C.quad(*a_)) if sd > 0 else (lambda a_, b_, c_, d_, *r_: C.quad(d_, c_, b_, a_, *r_))
                f(p(t1, .62, sd*.506), p(t1, 1, sd*.506), p(t2, 1, sd*.506), p(t2, .62, sd*.506), tr_, "paint", "inferred"); f(p(t1, .05, sd*.50), p(t1, .62, sd*.504), p(t2, .62, sd*.504), p(t2, .05, sd*.50), (150, 152, 154), "metal", "inferred")
    P, N, I_ = np.concatenate(C.P), np.concatenate(C.N).copy(), np.concatenate(C.C)[:, 3]; _, iv = np.unique(np.round(P, 4), axis=0, return_inverse=True); iv = iv.ravel(); o_ = np.argsort(iv); sp = np.split(o_, np.flatnonzero(np.diff(iv[o_]))+1); N2_ = N.copy()
    for g_ in sp:
        k = N[g_]@N[g_].T > .72; v_ = k@N[g_]; N2_[g_] = v_/np.linalg.norm(v_, axis=1)[:, None]
    C.N = [N2_]; return C
GLS = (24, 28, 32); cars = np.array(cars); pal = np.array([(.82, .83, .84), (.10, .10, .11), (.42, .43, .45), (.62, .63, .65), (.88, .88, .86), (.10, .14, .24), (.36, .07, .07), (.22, .23, .24), (.50, .48, .43)])
for kd, sel in (("sedan", cars[:, 4] < 1.6), ("suv", cars[:, 4] >= 1.6)):
    s = cars[sel]
    if len(s): emit(f"vehicles_{kd}", car(kd), [M4(X, Y, Z(X, Y), L_, ht, Wd, yaw) for X, Y, L_, Wd, ht, yaw in s], "vehicles", "hero2", pal[[zlib.crc32(b"%d%d" % (X*10, Y*10)) % len(pal) for X, Y in s[:, :2]]])
OBJ += [dict(kind="vehicle", x=round(v[0]+E0, 2), y=round(v[1]+N0, 2), length=round(v[2], 2), width=round(v[3], 2), height=round(v[4], 2)) for v in cars]
# ---------- poles: thin vertical returns outside buildings and crowns
q = (c == 1) & (h > .8) & (h < 13); q[q] = ~shapely.contains_xy(FB, x[q], y[q]); r5 = .5; W5, H5 = int((X1-X0)/r5), int((Y1-Y0)/r5); kb = ((Y1-y[q])/r5).astype(int)*W5+((x[q]-X0)/r5).astype(int); lv = np.floor(h[q]/.5).astype(int); oc = np.zeros((W5*H5, 27), bool); oc[kb, lv] = 1; low = oc[:, 2:8].sum(1).reshape(H5, W5); cand = (low >= 4)
veg5 = nd.zoom(vm.astype("f4"), .5, order=1)[:H5, :W5] > .5; wide = nd.binary_opening(low >= 3, np.ones((3, 3))); lb, n = nd.label(cand, np.ones((3, 3))); px, py, ph = x[q], y[q], h[q]; from scipy.spatial import cKDTree; tk = cKDTree(np.c_[px, py]); poles = []
MON = np.array([94.2, -1291.1]); PYL = np.array([67.5, -1276.])
vegat = lambda X, Y: vm[int((Y1-Y)/R), int((X-X0)/R)] and ch[int((Y1-Y)/R), int((X-X0)/R)] > 3; md = (ph > 1) & (ph < 3); S_ = np.flatnonzero(md); S_ = S_[ROAD.distance(shapely.points(px[S_], py[S_])) < 9]; nb_ = tk.query_ball_point(np.c_[px[S_], py[S_]], .35); C_ = []
for q__, i_ in zip(S_, nb_):                       # a pole is a tight vertical run of returns with little else within 1.2 m
    if len(i_) < 5: continue
    b_ = len(np.unique(np.floor(ph[i_]/.4)))
    if b_ >= 4: C_.append((b_, len(i_), np.median(px[i_]), np.median(py[i_])))
C_ = np.array(C_); C_ = C_[np.lexsort((-C_[:, 1], -C_[:, 0]))]; FBx = FOOT.difference(Front().zone(-2, 2.6)); shapely.prepare(FBx); hi_ = np.flatnonzero((ph > 4.5) & (ph < 8.3)); hi_ = hi_[~shapely.contains_xy(FBx.buffer(1.), px[hi_], py[hi_])]; hi_ = hi_[[not vegat(a, b) for a, b in zip(px[hi_], py[hi_])]]; hi_ = hi_[np.hypot(px[hi_]-MON[0], py[hi_]-MON[1]) > 3.6]; th = cKDTree(np.c_[px[hi_], py[hi_]])
for b_, n_, X, Y in C_:
    if any(np.hypot(X-p[0], Y-p[1]) < 1.5 for p in poles) or np.hypot(X-MON[0], Y-MON[1]) < 5.2 or np.hypot(X-PYL[0], Y-PYL[1]) < 3.5 or vegat(X, Y): continue
    wd = tk.query_ball_point((X, Y), 1.2)
    if len(wd) > 84 or n_/len(wd) < .27 or FBx.distance(shapely.Point(X, Y)) < .9: continue
    up = [i for i in tk.query_ball_point((X, Y), .55)]; ht = float(np.sort(ph[up])[-2]); seen = set(); fr = list(th.query_ball_point((X, Y), .8)) if ht > 4.4 else []       # follow the arm outward through touching returns
    while fr:
        i = fr.pop()
        if i in seen: continue
        seen.add(i); fr += [j for j in th.query_ball_point(th.data[i], .75) if j not in seen and np.hypot(*(th.data[j]-[X, Y])) < 9]
    arm = np.zeros(2); za = 0.
    if len(seen) >= 6: o_ = th.data[list(seen)]-[X, Y]; rr = np.hypot(*o_.T); arm = o_[np.argsort(-rr)[:4]].mean(0); za = float(np.median(ph[hi_][list(seen)][rr > .5*rr.max()]))
    poles.append((X, Y, ht, *arm, za))
st = gpd.read_parquet(f"{CACHE}/osm_street.parquet").cx[E0+X0:E0+X1, N0+Y0:N0+Y1]; tags = [json.loads(t) if isinstance(t, str) else t for t in st.tags]; pts = lambda k, *vs: [(q.x-E0, q.y-N0, t) for q, t in zip(st.geometry, tags) if q.geom_type == "Point" and t.get(k) in vs]
sig = np.array([p[:2] for p in pts("highway", "traffic_signals")]+[p[:2] for p in pts("crossing", "traffic_signals")]); BK = (30, 33, 32); GB = (236, 232, 218)
U1, L1 = Mesh(), Mesh()     # street poles, lamp globes
def base(X, Y, z0, r): U1.lathe((X, z0-.05, -Y), [(0, 0), (r*2.6, 0), (r*2.6, .22), (r*2.2, .30), (r*2.0, .62), (r*1.4, .74), (r*1.25, .95), (r, 1.02)], BK, "metal", "photo", 12)
def lantern(X, Y, z0): U1.lathe((X, z0, -Y), [(.02, -.18), (.09, -.12), (.12, 0)], BK, "metal", "photo", 10); L1.lathe((X, z0, -Y), [(.11, 0), (.19, .14), (.20, .28), (.13, .42), (.05, .47)], GB, "paint", "photo", 12); U1.lathe((X, z0+.42, -Y), [(.13, 0), (.07, .07), (.02, .17)], BK, "metal", "photo", 8)
def head(X, Y, z0, d):      # three-lens signal facing d
    d = d/np.hypot(*d); s_ = np.array([-d[1], d[0]]); o = np.array([X, Y])-s_*.17-d*.1; U1.box((o[0], z0, -o[1]), (s_[0]*.34, 0, -s_[1]*.34), (0, 1.05, 0), (d[0]*.2, 0, -d[1]*.2), (28, 29, 28), "paint", "photo")
    for k, cl in enumerate(((60, 214, 120), (70, 52, 16), (72, 20, 18))):
        cc = np.array([X, Y])+d*.105; zc = z0+.18+.34*k; t = np.linspace(0, 2*np.pi, 13); P = [(cc[0]+s_[0]*np.cos(a)*.12, zc+np.sin(a)*.12, -(cc[1]+s_[1]*np.cos(a)*.12)) for a in t]; U1.add([(cc[0], zc, -cc[1])]+P, (d[0], 0, -d[1]), None, cl, "glow" if k == 0 else "paint", "inferred", [[0, i+1, i+2] for i in range(12)])
FLAG = [(63.1, -1275.0), (59.5, -1280.6), (58.2, -1287.0)]           # flagpoles in front of the arena, lidar tops 7.3, 11.1 and 8.0 m
kinds = {}; hc_ = json.load(open(f"{ROOT}/data/manual/hamilton_curbs.json")); Wa = np.array(hc_["west"])/np.hypot(*hc_["west"]); Na = np.array([Wa[1], -Wa[0]]); Na = Na if Na[1] > 0 else -Na; Oa = np.array(hc_["origin"])-[E0, N0]
# covered frontage on the south side of the 700 block. Lidar section: post row 9.6 m south of the axis, 4.4 m tall, roof falling from 3.6 m at the wall to 3.1 m at the posts
CV = lambda s_, t_: Oa+Wa*s_+Na*t_
for s_ in np.arange(41., 66., 3.): a_, b_ = CV(s_, -12.3), CV(s_+3., -9.4); Q4_ = [CV(s_, -12.3), CV(s_, -9.4), CV(s_+3., -9.4), CV(s_+3., -12.3)]; hs_ = (3.6, 3.1, 3.1, 3.6); zz_ = [Zs(*CV(s_+k_, -9.)) for k_ in (0, 0, 3., 3.)]; F_ = [(q_[0], z_+h_, -q_[1]) for q_, z_, h_ in zip(Q4_, zz_, hs_)]; up_ = np.cross(np.subtract(F_[1], F_[0]), np.subtract(F_[3], F_[0]))[1] > 0; U1.quad(*(F_ if up_ else F_[::-1]), (74, 78, 80), "metal", "measured"); lo_ = [(q_[0], q_[1]-.1, q_[2]) for q_ in F_]; U1.quad(*(lo_[::-1] if up_ else lo_), (150, 148, 142), "paint", "inferred"); fr_ = [lo_[1], lo_[2], F_[2], F_[1]]; nf_ = np.cross(np.subtract(fr_[1], fr_[0]), np.subtract(fr_[3], fr_[0])); U1.quad(*(fr_ if nf_[0]*Na[0]-nf_[2]*Na[1] > 0 else fr_[::-1]), (74, 78, 80), "metal", "measured")
for X, Y, ht, ax, ay, zarm in poles:
    if ROAD.buffer(-.6).contains(shapely.Point(X, Y)): continue
    z0 = Z(X, Y); al = np.hypot(ax, ay); ds = np.hypot(*(sig-[X, Y]).T).min() if len(sig) else 99; near = shapely.ops.nearest_points(ROAD, shapely.Point(X, Y))[0]; to = np.array([near.x-X, near.y-Y]); to = to/max(np.hypot(*to), 1e-6); far = ROAD.distance(shapely.Point(X, Y)) > 9
    if ht < 2.2: continue
    q_ = np.array([X, Y])-Oa
    if 40 < q_@Wa < 67 and -10.2 < q_@Na < -9: kinds["canopy post"] = kinds.get("canopy post", 0)+1; U1.tube((X, z0-.05, -Y), (X, z0+ht, -Y), .07, .07, (74, 78, 80), "metal", "measured", 8); OBJ.append(dict(kind="canopy post", x=round(X+E0, 2), y=round(Y+N0, 2), height=round(ht, 2))); continue
    if any(np.hypot(X-a_, Y-b_) < 2.2 for a_, b_ in FLAG): continue
    if (al > 2.4 and ds < 30 and 4.8 < zarm < 7.4) or (ht > 4.7 and ds < 7 and al < 1):
        kinds["signal"] = kinds.get("signal", 0)+1; base(X, Y, z0, .11); U1.tube((X, z0, -Y), (X, z0+max(ht, zarm+.5), -Y), .11, .08, BK, "metal", "measured", 10); d = np.array([ax, ay]) if al > 2.4 else to*.35; za = z0+(zarm if al > 2.4 else min(ht-.3, 5.)); ht = max(ht, zarm+.5 if al > 2.4 else 0); U1.tube((X, za, -Y), (X+d[0], za+.15, -(Y+d[1])), .06, .04, BK, "metal", "measured" if al > 2 else "inferred", 8)
        pd = np.array([-d[1], d[0]]); C_ = np.array([X, Y])+d; o = sig[np.argmin(np.hypot(*(sig-[X, Y]).T))]; pd = pd if pd@(C_-o) > 0 else -pd
        head(C_[0], C_[1], za-.85, pd); [head(X+d[0]*.55, Y+d[1]*.55, za-.85, pd) for _ in range(int(al > 4))]; u_ = to; o_ = np.array([X, Y])+u_*.16; U1.box((o_[0]-.02, z0+2.25, -o_[1]-.2), (.24, 0, 0), (0, .42, 0), (0, 0, .4), (24, 25, 25), "paint", "inferred"); U1.box((X-.06, z0+1.05, -Y-.17), (.12, 0, 0), (0, .16, 0), (0, 0, .34), (206, 170, 40), "paint", "inferred")
    elif ht > 6.2:
        kinds["street light"] = kinds.get("street light", 0)+1; base(X, Y, z0, .10); U1.tube((X, z0, -Y), (X, z0+ht-.5, -Y), .10, .06, BK, "metal", "measured", 10); d = np.array([ax, ay])/al*min(al, 2.6) if 1.2 < al < 5 else to*1.9; k = 6; P = [np.array([X+d[0]*np.sin(a), z0+ht-.9+.9*np.sin(a)-.35*(1-np.cos(a)), -(Y+d[1]*np.sin(a))]) for a in np.linspace(0, np.pi/2, k)]; [U1.tube(p, q_, .035, .03, BK, "metal", "photo", 6) for p, q_ in zip(P[:-1], P[1:])]; e = P[-1]; U1.lathe((e[0], e[1]-.42, e[2]), [(.02, .42), (.09, .34), (.20, .16), (.21, .10)][::-1], BK, "metal", "photo", 12); L1.lathe((e[0], e[1]-.62, e[2]), [(.03, 0), (.12, .08), (.17, .20), (.19, .30)], GB, "paint", "photo", 12)
    elif ht > 3.2 and not far:
        kinds["twin lantern"] = kinds.get("twin lantern", 0)+1; hp = min(ht, 4.6)-.55; base(X, Y, z0, .075); U1.tube((X, z0+.9, -Y), (X, z0+hp, -Y), .075, .055, BK, "metal", "measured", 10); s_ = np.array([-to[1], to[0]])*.42; U1.tube((X-s_[0], z0+hp-.12, -(Y-s_[1])), (X+s_[0], z0+hp-.12, -(Y+s_[1])), .035, .035, BK, "metal", "photo", 6); U1.lathe((X, z0+hp-.1, -Y), [(.07, 0), (.09, .1), (.02, .3)], BK, "metal", "photo", 8)
        for sg in (1, -1): lantern(X+s_[0]*sg, Y+s_[1]*sg, z0+hp)
        U1.lathe((X, z0+2.35, -Y), [(.08, 0), (.34, .16), (.36, .22), (.08, .22)], BK, "metal", "photo", 12)
    elif not far:
        kinds["sign post"] = kinds.get("sign post", 0)+1; U1.tube((X, z0, -Y), (X, z0+ht, -Y), .03, .03, (92, 94, 94), "metal", "measured", 6); s_ = np.array([-to[1], to[0]]); o_ = np.array([X, Y])-s_*.15; U1.box((o_[0], z0+ht-.5, -o_[1]), (s_[0]*.3, 0, -s_[1]*.3), (0, .45, 0), (to[0]*.02, 0, -to[1]*.02), (206, 208, 208), "paint", "inferred")
    OBJ.append(dict(kind="pole", x=round(X+E0, 2), y=round(Y+N0, 2), height=round(ht, 2)))
# ---------- mapped small objects
for X, Y, t in pts("emergency", "fire_hydrant"):
    z0 = Zs(X, Y); U1.lathe((X, z0-.02, -Y), [(.16, 0), (.16, .06), (.10, .08), (.10, .46), (.14, .48), (.14, .53), (.11, .60), (.05, .68), (.02, .73)], (214, 176, 36), "paint", "mapped", 14); [U1.tube((X-a*.18, z0+.36, -Y-b*.18), (X+a*.18, z0+.36, -Y+b*.18), .05, .05, (214, 176, 36), "paint", "mapped", 8) for a, b in ((1, 0), (0, .8))]
for X, Y, t in pts("barrier", "bollard"): z0 = Zs(X, Y); U1.lathe((X, z0-.02, -Y), [(.12, 0), (.12, .12), (.08, .16), (.08, .8), (.11, .84), (.07, .95), (.01, 1.0)], BK, "metal", "mapped", 12)
def bench(X, Y, d):
    d = d/np.hypot(*d); s_ = np.array([-d[1], d[0]]); z0 = Zs(X, Y); f = lambda a, b, z_: (X+s_[0]*a+d[0]*b, z0+z_, -(Y+s_[1]*a+d[1]*b)); V = lambda a, b: (s_[0]*a+d[0]*b, 0, -(s_[1]*a+d[1]*b))
    for k in range(4): U1.box(f(-.85, .05+k*.11, .43), V(1.7, 0), (0, .035, 0), V(0, .09), (120, 84, 54), "paint", "inferred")
    for k in range(3): U1.box(f(-.85, -.02-k*.02, .55+k*.13), V(1.7, 0), (0, .09, 0), V(0, .035), (120, 84, 54), "paint", "inferred")
    for a in (-.7, .64): U1.box(f(a, 0, 0), V(.06, 0), (0, .43, 0), V(0, .45), BK, "metal", "inferred"); U1.box(f(a, -.05, .4), V(.06, 0), (0, .5, 0), V(0, .05), BK, "metal", "inferred")
for X, Y, t in pts("amenity", "bench"): near = shapely.ops.nearest_points(ROAD, shapely.Point(X, Y))[0]; bench(X, Y, np.array([near.x-X, near.y-Y])+1e-3)
for X, Y, t in pts("amenity", "waste_basket"): U1.lathe((X, Zs(X, Y)-.02, -Y), [(.24, 0), (.29, .9), (.31, .92), (.31, .98), (.12, 1.02)], BK, "metal", "mapped", 16)
fp = []
FP = [(a, b, 1) for a, b in FLAG]+[(X, Y, 0) for X, Y, t in pts("man_made", "flagpole") if min(np.hypot(X-a, Y-b) for a, b in FLAG) > 14]
for X, Y, ms in FP:
    nb = np.hypot(x-X, y-Y) < .8; ht = float(np.sort(h[nb & (c == 1)])[-2]) if (nb & (c == 1)).sum() > 3 else 0; hs = ht if ht > 6 else 9.; z0 = Zs(X, Y); fp.append(round(ht, 1)); U1.tube((X, z0, -Y), (X, z0+hs, -Y), .06, .03, (222, 224, 226), "metal", "measured" if ht > 6 else "inferred", 10); U1.ball((X, z0+hs+.05, -Y), .08, (206, 208, 210), "metal", "inferred"); U1.lathe((X, z0-.02, -Y), [(.2, 0), (.2, .06), (.09, .12), (.07, .3)], (206, 208, 210), "metal", "inferred", 12)
# ---------- planters, tactile pads
hc = json.load(open(f"{ROOT}/data/manual/hamilton_curbs.json")); W2 = np.array(hc["west"])/np.hypot(*hc["west"]); N2 = np.array([W2[1], -W2[0]]); N2 = N2 if N2[1] > 0 else -N2; O2 = np.array(hc["origin"])-[E0, N0]; xy = lambda q_: O2+np.asarray(q_, float)[:, :1]*W2+np.asarray(q_, float)[:, 1:]*N2; SH = []
def ringwall(P, hgt, th, col, mat, src):
    P = P if shapely.is_ccw(shapely.LinearRing(P)) else P[::-1]; I_ = np.asarray(shapely.Polygon(P).buffer(-th, join_style="mitre").exterior.coords)[:-1]; I_ = I_ if shapely.is_ccw(shapely.LinearRing(I_)) else I_[::-1]; j = np.argmin(np.hypot(*(I_-P[0]).T)); I_ = np.roll(I_, -j, 0)
    for a in range(len(P)):
        b = (a+1) % len(P); za, zb_ = Zs(*P[a]), Zs(*P[b]); zt = max(Zs(*q_) for q_ in P)*0+np.mean([Zs(*q_) for q_ in P])+hgt; f = lambda q_, z_: (q_[0], z_, -q_[1]); U1.quad(f(P[a], za-.4), f(P[b], zb_-.4), f(P[b], zt), f(P[a], zt), col, mat, src); U1.quad(f(P[a], zt), f(P[b], zt), f(I_[b % len(I_)], zt), f(I_[a % len(I_)], zt), col, mat, src); U1.quad(f(I_[b % len(I_)], zt-.3), f(I_[a % len(I_)], zt-.3), f(I_[a % len(I_)], zt), f(I_[b % len(I_)], zt), col, mat, src)
    return zt, shapely.Polygon(I_)
for P in hc["planters"]:
    zt, q_ = ringwall(xy(P), .12, .22, (168, 162, 150), "stone", "measured"); bx = q_.bounds; pr = rng.random((int(q_.envelope.area*2.4), 2))*[bx[2]-bx[0], bx[3]-bx[1]]+bx[:2]; SH += [(p[0], p[1], zt-.2, .32+.25*rng.random(), .45+.4*rng.random()) for p in pr[shapely.contains_xy(q_, *pr.T)]]
for X, Y, r, t in tr:                              # square tree pits measured beside Hamilton
    if ROAD.distance(shapely.Point(X, Y)) < 5 and not ROAD.contains(shapely.Point(X, Y)):
        P = np.array([X, Y])+np.array([[-.75, -.75], [.75, -.75], [.75, .75], [-.75, .75]])@np.array([W2, N2]); z_ = [Zs(*q_)+.012 for q_ in P]; f = [(q_[0], a, -q_[1]) for q_, a in zip(P, z_)]; f = f if shapely.is_ccw(shapely.LinearRing(P)) else f[::-1]; U1.quad(*f, (74, 60, 48), "soil", "measured")
def shrub(seed):
    q_ = np.random.default_rng(seed); T = Mesh(); n = 420; d = q_.normal(size=(n, 3)); d[:, 1] = abs(d[:, 1]); d /= np.linalg.norm(d, axis=1)[:, None]; C = d*(.55+.45*q_.random((n, 1))); a = q_.normal(size=(n, 3)); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(a, d); s = .16; P = np.stack([C-a*s, C+b*s*.5, C+a*s, C-b*s*.5], 1).reshape(-1, 3); i = np.arange(n)[:, None]*4; T.add(P, np.repeat(d, 4, 0), None, np.repeat(np.clip(np.array([74, 104, 50])+(q_.random((n, 1))-.5)*44, 0, 255), 4, 0).astype("u1"), "leaf", "inferred", np.c_[i, i+1, i+2, i, i+2, i+3]); return T
mk_ = np.load(f"{CACHE}/hero_marks.npz"); Qm, D_ = mk_["q"], mk_["d"]; cm = Qm.mean(1); bar = (D_[:, 1] > 1.7) & (D_[:, 1] < 4.6) & (D_[:, 0] > .3); ib = np.flatnonzero(bar); e = Qm[ib][:, 1]-Qm[ib][:, 0]; e2 = Qm[ib][:, 2]-Qm[ib][:, 1]; lg = np.where((np.hypot(*e.T) > np.hypot(*e2.T))[:, None], e, e2); lg /= np.hypot(*lg.T)[:, None]; pr = cKDTree(cm[ib]).query_pairs(2.6); par = list(range(len(ib)))
def fd(a):
    while par[a] != a: a = par[a]
    return a
for a, b in pr:
    v_ = cm[ib][b]-cm[ib][a]; v_ = v_/np.hypot(*v_)
    if abs(lg[a]@lg[b]) > .94 and abs(v_@lg[a]) < .4: par[fd(a)] = fd(b)
grp = {}; [grp.setdefault(fd(a), []).append(a) for a in range(len(ib))]; cross = 0; npad = 0
for G_ in grp.values():
    if len(G_) < 4: continue
    P = cm[ib][G_]; mean = P.mean(0); w_ = np.linalg.svd(P-mean)[2][0]; cross += 1; hw = D_[ib][G_][:, 1].mean()/2
    for sg in (1, -1):
        e_ = mean+w_*sg*np.abs((P-mean)@w_).max(); 
        for k in np.arange(0, 6, .1):
            if not ROAD.contains(shapely.Point(e_+w_*sg*k)): break
        else: continue
        s_ = np.array([-w_[1], w_[0]]); hb = min(hw, .75); ok = False
        for k2 in np.arange(.2, 2.2, .1):                 # slide back until the whole pad sits on the sidewalk
            o_ = e_+w_*sg*(k+k2); q_ = [o_-s_*hb, o_-s_*hb+w_*sg*.62, o_+s_*hb+w_*sg*.62, o_+s_*hb]; ok = ROAD.distance(shapely.Polygon(q_)) > .16
            if ok: break
        if not ok or FOOT.intersects(shapely.Polygon(q_)): continue
        npad += 1
        for i_ in range(5):
            for j_ in range(2):
                c_ = [o_+s_*hb*(2*u_/5-1)+w_*sg*.31*v_ for u_, v_ in ((i_, j_), (i_, j_+1), (i_+1, j_+1), (i_+1, j_))]; c_ = c_ if shapely.is_ccw(shapely.LinearRing(c_)) else c_[::-1]; U1.quad(*[(a[0], Zs(*a)+.022, -a[1]) for a in c_], (150, 62, 44), "paint", "inferred")
PZ = shapely.box(38, -1335, 135, -1228); q = (h > .28) & (h < 1.7) & (c != 2) & (x > 38) & (x < 135) & (y > -1335) & (y < -1228); cl = np.bincount(key(q), minlength=W*H).reshape(H, W) >= 1; hm = np.zeros(W*H, "f4"); np.maximum.at(hm, key(q), h[q]); hm = hm.reshape(H, W); tl = tall > 2.6; cl &= ~nd.binary_dilation(tl, iterations=1) & ~bm; cl = nd.binary_closing(cl, iterations=1); lb, n = nd.label(cl); kinds_l = dict(planter=0, bollard=0, wall=0); carp = shapely.union_all([shapely.Point(v[0], v[1]).buffer(2.6) for v in cars])
for k_, sl in enumerate(nd.find_objects(lb)):
    a = lb[sl] == k_+1; ar_ = a.sum()*R*R
    if ar_ < .12 or ar_ > 26: continue
    ii, jj = np.nonzero(a); P = np.c_[X0+(jj+sl[1].start+.5)*R, Y1-(ii+sl[0].start+.5)*R]; cc = P.mean(0); ht = float(np.percentile(hm[sl][a], 70)); pt_ = shapely.Point(cc)
    if ROAD.contains(pt_) or carp.contains(pt_) or np.hypot(*(cc-MON)) < 7.5 or np.hypot(*(cc-PYL)) < 1. or any(np.hypot(*(cc-p[:2])) < .9 for p in poles) or any(np.hypot(cc[0]-a_, cc[1]-b_) < .9 for a_, b_ in FLAG): continue
    z0 = Zs(*cc); rq = shapely.MultiPoint(P).buffer(R/2).minimum_rotated_rectangle; co_ = np.asarray(rq.exterior.coords)[:4]; e = co_[1]-co_[0], co_[2]-co_[1]; l = [np.hypot(*w) for w in e]; i_ = int(l[1] > l[0]); lo_, wi_ = l[i_], l[1-i_]; u_ = e[i_]/lo_; w2 = np.array([-u_[1], u_[0]]); src_ = "measured"
    if ar_ < .55 and lo_ < 1.1 and .6 < ht < 1.4:
        kinds_l["bollard"] += 1; U1.lathe((cc[0], z0-.02, -cc[1]), [(.13, 0), (.13, .12), (.09, .16), (.09, ht-.18), (.12, ht-.14), (.08, ht-.03), (.01, ht)], BK, "metal", src_, 12)
    elif lo_ > 1.8 and wi_ < 1.3 and ar_/(lo_*wi_) > .45:
        kinds_l["wall"] += 1; wt = np.clip(wi_-.2, .35, .9); o_ = cc-u_*(lo_-.2)/2-w2*wt/2; hh_ = min(ht, .95); U1.box((o_[0], z0-.2, -o_[1]), (u_[0]*(lo_-.2), 0, -u_[1]*(lo_-.2)), (0, hh_+.2, 0), (w2[0]*wt, 0, -w2[1]*wt), (176, 171, 160), "stone", src_)
    elif 1. < ar_ < 26 and lo_/wi_ < 2.6 and ar_/(lo_*wi_) > .5 and ht < 1.5:
        kinds_l["planter"] += 1; a_, b_ = lo_/2-.1, wi_/2-.1; t_ = np.linspace(0, 2*np.pi, 25)[:-1]; ringwall(np.array([cc+u_*np.cos(v)*a_+w2*np.sin(v)*b_ for v in t_]), .42, .2, (178, 173, 162), "stone", src_); SH += [(*(cc+u_*(r_[0]*2-1)*(a_-.45)*.72+w2*(r_[1]*2-1)*(b_-.45)*.72), z0+.3, .3+.25*r_[2], max(.35, ht-.3)*(.8+.4*r_[3])) for r_ in rng.random((max(3, int(a_*b_*5)), 4))]
print("plaza objects", kinds_l)
if SH: emit("planter_shrubs", shrub(3), [M4(X, Y, z_, r, t, r, rng.random()*6) for X, Y, z_, r, t in SH], "vegetation", "hero2", [[.8+.4*a, .85+.3*b, .8] for a, b in rng.random((len(SH), 2))])
# ---------- Soldiers and Sailors Monument: heights and radii from lidar, look from the 2023 photograph
mz = 111.0; K = Mesh(); ST, BZ = (190, 183, 168), (70, 78, 66); cx, cy = MON; ang = np.arctan2(-W2[1], -W2[0])
def sq(r0, r1, y0, y1, col=ST, mat="stone", src="measured"):
    a = ang+np.pi/4+np.arange(4)*np.pi/2; f = lambda r, y_: [(cx+r*np.sqrt(2)*np.cos(t), mz+y_, -(cy+r*np.sqrt(2)*np.sin(t))) for t in a]; A_, B_ = f(r0, y0), f(r1, y1)
    for i in range(4): j = (i+1) % 4; K.quad(A_[i], A_[j], B_[j], B_[i], col, mat, src)
def step(r0, y0, y1, r1): sq(r0, r0, y0, y1); a = ang+np.pi/4+np.arange(4)*np.pi/2; f = lambda r: [(cx+r*np.sqrt(2)*np.cos(t), mz+y1, -(cy+r*np.sqrt(2)*np.sin(t))) for t in a]; A_, B_ = f(r0), f(r1); [K.quad(A_[i], A_[(i+1) % 4], B_[(i+1) % 4], B_[i], ST, "stone", "measured") for i in range(4)]
for a in ((4.4, -.5, .02, 3.45), (3.45, .02, .30, 2.95), (2.95, .30, .62, 2.62), (2.62, .62, .94, 2.28), (2.28, .94, 1.28, 1.92), (1.92, 1.28, 1.62, 1.58), (1.58, 1.62, 1.95, 1.34)): step(*a)
sq(1.34, 1.30, 1.95, 2.35); sq(1.22, 1.20, 2.35, 5.45); sq(1.20, 1.46, 5.45, 5.72, src="photo"); sq(1.46, 1.46, 5.72, 5.95, src="measured"); step(1.46, 5.95, 5.96, .9); step(1.34, 2.35, 2.351, 1.2)
pr_ = [(1.05, 5.9), (1.05, 6.3), (1.08, 6.5), (.92, 6.7), (.80, 6.95), (.735, 7.2)]
for y_ in (8.2, 10.1, 12.0, 13.9, 15.8, 17.7): r = np.interp(y_, [8, 19], [.71, .61]); pr_ += [(r+.012, y_-.14), (r+.055, y_-.10), (r+.055, y_+.10), (r+.012, y_+.14)]
pr_ += [(.60, 19.3), (.66, 19.5), (.70, 19.7), (.98, 20.15), (1.08, 20.3), (1.08, 21.0), (.96, 21.15), (.96, 21.3), (.62, 21.35), (.58, 21.6), (.58, 23.0), (.66, 23.1), (.66, 23.3), (.45, 23.5), (0, 23.5)]; K.lathe((cx, mz, -cy), pr_, ST, "stone", "measured", 28)
def figure(px_, py_, z_, H_, face, col, arm=False, src="photo"):
    f = np.array([np.cos(face), np.sin(face)]); s_ = np.array([-f[1], f[0]]); L_ = lambda a, b, y_: (px_+f[0]*a+s_[0]*b, z_+y_*H_, -(py_+f[1]*a+s_[1]*b)); K.lathe((px_, z_, -py_), [(r*H_, y_*H_) for r, y_ in ((.155, 0), (.15, .04), (.125, .25), (.105, .45), (.085, .58), (.105, .68), (.115, .76), (.075, .82), (.033, .845), (.033, .87))], col, "metal", src, 14); K.ball(L_(0, 0, .925), .062*H_, col, "metal", src, 1.2, 12)
    if arm: K.tube(L_(0, .10*H_, .78), L_(.02*H_, .15*H_, .97), .032*H_, .026*H_, col, "metal", src); K.tube(L_(.02*H_, .15*H_, .97), L_(.03*H_, .155*H_, 1.16), .026*H_, .018*H_, col, "metal", src); K.ball(L_(.03*H_, .155*H_, 1.18), .03*H_, col, "metal", src, 1.4, 8)
    else: K.tube(L_(0, .10*H_, .78), L_(.06*H_, .14*H_, .55), .03*H_, .024*H_, col, "metal", src); K.tube(L_(.1*H_, .15*H_, 0), L_(.1*H_, .15*H_, 1.0), .012*H_, .010*H_, col, "metal", src, 6)
    K.tube(L_(0, -.10*H_, .78), L_(.05*H_, -.13*H_, .56), .03*H_, .024*H_, col, "metal", src); K.tube(L_(.05*H_, -.13*H_, .56), L_(.13*H_, -.09*H_, .47), .024*H_, .02*H_, col, "metal", src)
figure(cx, cy, mz+23.5, 3.55, ang+np.pi, (96, 104, 92), True)
for k in range(4):                                  # corner figures on pedestals: position and 4.5 m top from lidar, pose generic. Faces: bronze panel and the pair of angled flagstaffs seen in 2023
    a = ang+np.pi/4+k*np.pi/2; p = np.array([cx, cy])+np.array([np.cos(a), np.sin(a)])*2.9*np.sqrt(2)*.985; K.lathe((p[0], mz, -p[1]), [(.62, -.2), (.62, .35), (.52, .42), (.50, 2.05), (.60, 2.15), (.60, 2.35), (0, 2.36)], ST, "stone", "measured", 4*4); figure(p[0], p[1], mz+2.35, 2.1, a, BZ)
    a = ang+k*np.pi/2; d = np.array([np.cos(a), np.sin(a)]); s_ = np.array([-d[1], d[0]]); q_ = np.array([cx, cy])+d*1.2-s_*.6; K.box((q_[0], mz+3.0, -q_[1]), (s_[0]*1.2, 0, -s_[1]*1.2), (0, 1.7, 0), (d[0]*.07, 0, -d[1]*.07), BZ, "metal", "photo")
    e0, e1 = np.array([cx, cy])+d*1.0, np.array([cx, cy])+d*3.2; K.tube((e0[0], mz+6.0, -e0[1]), (e1[0], mz+7.2, -e1[1]), .03, .02, (206, 200, 184), "metal", "measured", 6)
    for j in range(7):                                 # limp flag, plain stripes
        f0, f1 = (e0*(1-v)+e1*v for v in (.52+j*.06, .52+(j+1)*.06)); y0, y1_ = (6.0+1.2*v for v in (.52+j*.06, .52+(j+1)*.06)); dr = .95+.08*(j % 2); bl = j > 4; cl_ = (150, 36, 40) if j % 2 == 0 else (222, 218, 208)
        K.quad((f0[0], mz+y0-dr, -f0[1]), (f1[0], mz+y1_-dr, -f1[1]), (f1[0], mz+y1_, -f1[1]), (f0[0], mz+y0, -f0[1]), (38, 48, 92) if bl else cl_, "paint", "photo")
OBJ.append(dict(kind="monument", x=round(cx+E0, 2), y=round(cy+N0, 2), height=27.74)); emit("soldiers_and_sailors_monument", K, layer="landmark", mat="hero2")
# ---------- arena banner pylon: position and height measured, screen left blank
pz = Zs(*PYL); nb = (np.hypot(x-PYL[0], y-PYL[1]) < 3) & (c == 1) & (h > 4); PC = np.median(np.c_[x[nb], y[nb]], 0) if nb.sum() > 20 else PYL; w_ = np.linalg.svd(np.c_[x[nb], y[nb]]-PC, full_matrices=False)[2][0] if nb.sum() > 20 else N2; ph_ = float(np.percentile(h[nb], 99)) if nb.sum() else 12; ex = np.abs((np.c_[x[nb], y[nb]]-PC)@w_); hw = float(np.clip(np.percentile(ex, 97), 1., 1.8)) if nb.sum() else 1.4; SV = (186, 190, 194)
for sg in (1, -1): p = PC+w_*sg*hw*.82; U1.tube((p[0], pz-.1, -p[1]), (p[0], pz+ph_-.5, -p[1]), .26, .26, SV, "metal", "measured", 16)
d = np.array([-w_[1], w_[0]]); q_ = PC-w_*hw*.6-d*.14; U1.box((q_[0], pz+3.9, -q_[1]), (w_[0]*hw*1.2, 0, -w_[1]*hw*1.2), (0, ph_-4.8, 0), (d[0]*.28, 0, -d[1]*.28), (26, 28, 32), "paint", "photo"); q_ = PC-w_*hw*1.15-d*.45; U1.box((q_[0], pz+ph_-.55, -q_[1]), (w_[0]*hw*2.3, 0, -w_[1]*hw*2.3), (0, .55, 0), (d[0]*.9, 0, -d[1]*.9), SV, "metal", "measured")
emit("poles_signals_and_fixtures", U1, mat="hero2"); emit("lamp_globes", L1, mat="hero2")
sz = lvb.pack("H_street", dict(parts=PARTS), ARR, f"{TILES}/H_street.js"); json.dump(OBJ, open(f"{ROOT}/data/hamilton_street_objects.json", "w"))
print("trees", len(tr), "vehicles", len(cars), "poles", kinds, "crosswalks", cross, "pads", npad, "flagpole tops", fp, "pylon", np.round(PC, 1), round(ph_, 1), round(hw, 2), "shrubs", len(SH)); print(STAT, "MB", round(sz/1e6, 1), round(time.time()-t0), "s")
