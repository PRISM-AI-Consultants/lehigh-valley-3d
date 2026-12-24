"""Street-level buildings for the Hamilton Street detail area.
MEASURED: footprint (OSM), every roof level and setback (2024 lidar), wall bottoms (bare earth). INFERRED: window rhythm, storefront layout, materials, cornices.
PHOTO: a few buildings follow dated, openly licensed photographs (see docs/REFERENCES.md). No signs, names or logos are invented."""
import time, zlib, mapbox_earcut as ec, lvb, massing as MS, importlib, sys
from rasterio.features import rasterize; from rasterio.transform import from_origin
from hero_lib import *
t0 = time.time(); B = bldg(); g = np.load(f"{CACHE}/hero_ground.npz"); G = Grid(np.where(g["in_r"], g["zr"], g["zs"]), X0, Y1, .2); Gs = Grid(g["zs"], X0, Y1, .2); ROAD = shapely.from_wkb(open(f"{CACHE}/hero_road.wkb", "rb").read())
class QM(Mesh):
    def __init__(s): super().__init__(); s.q = []
    def quad(s, a, b, c, d, col, mat, src, uv=None): s.q.append((*a, *b, *c, *d, *col, MAT[mat], SRC[src], *((uv[0], uv[1]) if uv is not None else (0., 0.))))
    def flush(s):
        if not s.q: return
        q = np.array(s.q, float); s.q = []; P = q[:, :12].reshape(-1, 4, 3); e1 = P[:, 1]-P[:, 0]; e2 = P[:, 3]-P[:, 0]; n = np.cross(e1, e2); l = np.linalg.norm(n, axis=1); k = l > 1e-7; q, P, e1, e2, n, l = q[k], P[k], e1[k], e2[k], n[k], l[k]; m = len(q); w, h = np.linalg.norm(e1, axis=1), np.linalg.norm(e2, axis=1); U = np.zeros((m, 4, 2)); U[:, 1, 0] = w; U[:, 2] = np.c_[w, h]; U[:, 3, 1] = h; U += q[:, None, 17:19]
        i = np.arange(m)[:, None]*4; s.P.append(P.reshape(-1, 3).astype("f4")); s.N.append(np.repeat(n/l[:, None], 4, 0).astype("f4")); s.U.append(U.reshape(-1, 2).astype("f4")); s.C.append(np.repeat(q[:, 12:16], 4, 0).astype("u1")); s.E.append(np.repeat(q[:, 16], 4).astype("u1")); s.I.append((np.c_[i, i+1, i+2, i, i+2, i+3]+s.n).ravel().astype("u4")); s.n += m*4
M = QM(); BR = [(116, 74, 62), (128, 86, 70), (104, 70, 60), (142, 104, 84), (122, 92, 78)]; LT = [(196, 184, 162), (178, 168, 150), (206, 200, 186), (168, 160, 146), (188, 172, 146)]; GY = [(150, 148, 142), (126, 128, 128), (170, 166, 158)]
def S(**k): return dict(dict(wall=(122, 70, 54), mat="brick", trim=(196, 188, 170), tmat="stone", frame=(52, 50, 46), gf=4.5, fh=3.7, bay=2.7, ww=1.35, wh=2.05, sill=.8, rec=.2, store=True, corn=.5, kind="punched", src="inferred"), **k)
SPEC = {  # building id: look. src=photo means the look follows a dated licensed photograph
 "w43022965": S(kind="deco", wall=(150, 118, 84), trim=(186, 166, 134), bay=2.55, ww=1.3, wh=2.1, fh=3.75, gf=6.2, corn=0, src="photo", store=True),
 "w317528825": S(kind="curtain", wall=(188, 192, 195), mat="metal", trim=(206, 208, 210), fh=4.6, bay=2.7, corn=0, gf=5.6, store=False),
 "w1347610958": S(kind="curtain", wall=(178, 176, 170), mat="precast", fh=4.1, bay=1.6, gf=5.2, corn=0), "w440519272": S(kind="curtain", wall=(118, 80, 68), mat="brick", fh=4.3, bay=1.6, gf=5.4, corn=0),
 "w440112943": S(kind="curtain", wall=(92, 98, 104), mat="metal", fh=4.2, bay=1.5, gf=5.6, corn=0), "w740405198": S(kind="curtain", wall=(160, 160, 158), mat="metal", fh=4.2, bay=1.5, gf=5.4, corn=0),
 "w1447746157": S(kind="curtain", wall=(176, 178, 180), mat="metal", fh=5.2, bay=2.2, gf=5.6, corn=0),
 "w440112946": S(kind="ribbon", wall=(196, 188, 172), mat="precast", fh=3.6, bay=6, gf=4.6, corn=0, src="photo"),       # pale tower with dark window bands beside the monument, 2023 photo
 "w440112948": S(wall=(172, 164, 146), mat="stone", bay=2.8, fh=3.6, gf=5.5, corn=.8), "w440112939": S(kind="frame", wall=(168, 164, 156), mat="precast", fh=4.1, bay=6.5, gf=4.6, corn=0)}
def spec(i, r, area, hgt):
    if i in SPEC: return SPEC[i]
    h = zlib.crc32(i.encode()); a, b = (h & 255)/255, (h >> 8 & 255)/255; t = r.building; pk = lambda L: tuple(int(np.clip(v+(b-.5)*16, 0, 255)) for v in L[h % len(L)]); lv = float(r.levels) if str(r.levels).replace(".", "").isdigit() else None
    if t == "parking" or "Deck" in str(r["name"]) or "Garage" in str(r["name"]): return S(kind="deck", wall=pk(GY), mat="precast", fh=3.1, bay=8, gf=3.4, corn=0, store=False)
    if t in ("house", "semidetached_house", "garage"): return S(wall=pk(BR if a < .6 else LT), mat="brick" if a < .6 else "paint", gf=3.1, fh=3.0, bay=2.3, ww=.95, wh=1.6, store=False, corn=.35)
    fh = float(np.clip((hgt-4.6)/(lv-1), 3.1, 4.4)) if lv and lv > 1 and hgt > 6 else 3.7
    if t == "construction": return S(kind="frame", wall=(168, 164, 156), mat="precast", bay=6.5, corn=0)
    if hgt > 26 or area > 1700: return S(kind="ribbon" if a < .35 else "punched", wall=pk(GY if a < .5 else BR), mat="precast" if a < .5 else "brick", fh=fh, bay=3.2, ww=1.9, wh=1.9, corn=.25)
    return S(wall=pk(BR if a < .58 else LT), mat="brick" if a < .58 else "stone" if a < .8 else "paint", trim=(206, 198, 180) if b < .6 else (92, 84, 74), fh=fh, bay=2.2+b*.7, ww=1.0+b*.35, wh=min(2.1, fh-1.3), corn=.45+.35*b)
TOP = np.zeros((int((Y1-Y0+80)/.5), int((X1-X0+80)/.5)), "f4"); TT = from_origin(X0-40, Y1+40, .5, .5); REG = {}
for i, r in B.iterrows():
    q = r.geometry; c = q.centroid
    if q.area < 45 or r.roof in ("gabled", "mansard", "hipped", "skillion") or r.building in ("church", "roof") or not (X0+8 < c.x < X1-8 and Y0+8 < c.y < Y1-8): continue
    if not shapely.box(X0+1, Y0+1, X1-1, Y1-1).contains(q): continue
    w = shapely.transform(q, lambda p: p+[E0, N0]); E, N, ins, T = MS.frame(w, .5); z = MS.sample_d24(E, N); L = MS.levels(z, ins, .5, sep=1.5, mina=9, simp=.45, q=w, T=T)
    if not L: continue
    REG[i] = [(shapely.transform(p, lambda a: a-[E0, N0]), h) for p, h in L if h > G(c.x, c.y)+1.8]
sh = sorted([(p, h) for L in REG.values() for p, h in L]+[(r.geometry, float(G(r.geometry.centroid.x, r.geometry.centroid.y))+(6.5)) for i, r in B.iterrows() if i not in REG], key=lambda t: t[1])
rasterize(sh, out=TOP, transform=TT); top = lambda x, y: TOP[np.clip(((Y1+40-y)/.5).astype(int), 0, TOP.shape[0]-1), np.clip(((x-X0+40)/.5).astype(int), 0, TOP.shape[1]-1)]
class Wall:
    """wall-plane helper: p(u, z, d) with d metres outward"""
    def __init__(s, a, b, n): s.a, s.L = a, float(np.hypot(*(b-a))); s.u = (b-a)/s.L; s.n = n
    def p(s, u, z, d=0.): q = s.a+s.u*u+s.n*d; return (q[0], z, -q[1])
    def rect(s, u0, u1, z0, z1, d, col, mat, src): 
        if u1-u0 > .005 and z1-z0 > .005: M.quad(s.p(u0, z0, d), s.p(u1, z0, d), s.p(u1, z1, d), s.p(u0, z1, d), col, mat, src, (u0, z0))
    def slab(s, u0, u1, z0, z1, d0, d1, col, mat, src, ends=True):
        """box standing proud of the wall from depth d0 to d1"""
        s.rect(u0, u1, z0, z1, d1, col, mat, src); M.quad(s.p(u0, z1, d1), s.p(u1, z1, d1), s.p(u1, z1, d0), s.p(u0, z1, d0), col, mat, src); M.quad(s.p(u0, z0, d0), s.p(u1, z0, d0), s.p(u1, z0, d1), s.p(u0, z0, d1), col, mat, src)
        if ends: M.quad(s.p(u0, z0, d0), s.p(u0, z0, d1), s.p(u0, z1, d1), s.p(u0, z1, d0), col, mat, src); M.quad(s.p(u1, z0, d1), s.p(u1, z0, d0), s.p(u1, z1, d0), s.p(u1, z1, d1), col, mat, src)
    def reveal(s, u0, u1, z0, z1, r, col, mat, src):
        M.quad(s.p(u0, z0, 0), s.p(u0, z0, -r), s.p(u0, z1, -r), s.p(u0, z1, 0), col, mat, src); M.quad(s.p(u1, z0, -r), s.p(u1, z0, 0), s.p(u1, z1, 0), s.p(u1, z1, -r), col, mat, src); M.quad(s.p(u0, z1, -r), s.p(u1, z1, -r), s.p(u1, z1, 0), s.p(u0, z1, 0), col, mat, src); M.quad(s.p(u0, z0, 0), s.p(u1, z0, 0), s.p(u1, z0, -r), s.p(u0, z0, -r), col, mat, src)
GL = (34, 42, 48)
def window(w, u0, u1, z0, z1, k, st, rail=True):
    s = "inferred" if st["src"] != "photo" else "photo"; r = st["rec"]; fr = st["frame"]; w.reveal(u0, u1, z0, z1, r, st["wall"], st["mat"], s); w.rect(u0, u1, z0, z1, -r, GL, "glass", s); f = .06
    for a, b, c, d in ((u0, u1, z0, z0+f), (u0, u1, z1-f, z1), (u0, u0+f, z0+f, z1-f), (u1-f, u1, z0+f, z1-f)): w.rect(a, b, c, d, -r+.03, fr, "metal", s)
    if rail: m = z0+(z1-z0)*.52; w.rect(u0+f, u1-f, m-.03, m+.03, -r+.035, fr, "metal", s)
    if k: w.slab(u0-.08, u1+.08, z0-.13, z0, 0, .07, st["trim"], st["tmat"], s)
def shop(w, u0, u1, z0, z1, st, rng):
    """one shopfront bay: bulkhead, display glass, transom, sign band left blank"""
    s = "inferred"; r = .28; top_ = max(min(z1-.75, z0+4.6), z0+2.6); tr = st["trim"]; dk = (44, 42, 40) if rng.random() < .7 else (92, 84, 72); w.rect(u0, u1, top_, z1-.12, .03, tr if rng.random() < .5 else dk, "paint", s); w.slab(u0, u1, z1-.18, z1, 0, .14, tr, st["tmat"], s)
    w.reveal(u0, u1, z0, top_, r, dk, "paint", s); door = u1-u0 > 2.2 and rng.random() < .5; dw = 1.05; du = u0+(u1-u0-dw)*rng.choice([0, .5, 1])
    w.rect(u0, u1, z0+.0, top_, -r, GL, "glass", s)
    for a, b in ([(u0, du), (du+dw, u1)] if door else [(u0, u1)]): w.slab(a, b, z0-.3, z0+.5, -r, -r+.12, dk, "paint", s, False)
    for u in np.linspace(u0, u1, max(2, int(round((u1-u0)/1.5))+1)): w.rect(max(u-.035, u0), min(u+.035, u1), z0, top_, -r+.05, dk, "metal", s)
    w.rect(u0, u1, z0+2.45, z0+2.53, -r+.05, dk, "metal", s)
    if rng.random() < .22 and u1-u0 > 1.8:
        cl = [(38, 60, 48), (92, 34, 32), (34, 44, 66), (60, 58, 54)][rng.integers(4)]; za, zb_ = z0+3.15, z0+2.55; M.quad(w.p(u0, zb_, 1.05), w.p(u1, zb_, 1.05), w.p(u1, za, .02), w.p(u0, za, .02), cl, "paint", s); M.quad(w.p(u0, za-.03, .02), w.p(u1, za-.03, .02), w.p(u1, zb_-.03, 1.05), w.p(u0, zb_-.03, 1.05), cl, "paint", s); w.rect(u0, u1, zb_-.2, zb_, 1.05, cl, "paint", s)
    if door: [w.rect(a, b, z0, z0+2.45, -r+.06, dk, "metal", s) for a, b in ((du, du+.09), (du+dw-.09, du+dw))]; w.rect(du, du+dw, z0, z0+.22, -r+.06, dk, "metal", s)
def facade(w, zb0, zb1, z1, g0, st, front, atgrade, party, rng, nm):
    """zb0/zb1 wall foot at each end, z1 top, g0 the building's reference grade for floor alignment"""
    L = w.L; zb = max(zb0, zb1); lo = min(zb0, zb1); kind = st["kind"]; src = "measured"; wl, mt = st["wall"], st["mat"]; ps = "photo" if st["src"] == "photo" else "inferred"
    if kind == "tier": return          # the entrance sweep draws these edges
    if party or L < 1.6 or z1-zb < 2.6: M.quad(w.p(0, zb0-.4), w.p(L, zb1-.4), w.p(L, z1), w.p(0, z1), wl if not party else tuple(int(v*.9) for v in wl), mt, src, (0, lo-.4)); w.slab(0, L, z1-.16, z1+.03, 0, .06, st["trim"], st["tmat"], ps, False); return
    if lo-.4 < zb: M.quad(w.p(0, zb0-.4), w.p(L, zb1-.4), w.p(L, zb), w.p(0, zb), wl, mt, src, (0, lo-.4))
    gl = [g0+st["gf"]+k*st["fh"] for k in range(-2, 40)]; gf = (next((v for v in gl if v-zb > st["gf"]*.72), zb+st["gf"])-zb if kind != "deck" else st["gf"]) if atgrade else 0; zc = z1-(.35 if st["corn"] else .25); zf = zb+gf if atgrade else zb; zf = zf if atgrade or kind == "deck" else next((v for v in gl if v >= zb+.25), zb); hz = st["bay"]; e = min(.45, L*.06); nb = max(1, int(round((L-2*e)/hz))); bw = (L-2*e)/nb
    if zf > zc-1: gf = 0; zf = zb
    if not atgrade and zf > zb and zf < zc-1: w.rect(0, L, zb, zf, 0, wl, mt, src)
    elif not atgrade: zf = zb
    if atgrade and gf:
        if front and st["store"]:
            n2 = max(1, int(round((L-2*e)/max(3.4, hz*1.35)))); b2 = (L-2*e)/n2; w.rect(0, e, zb, zf, 0, wl, mt, src); w.rect(L-e, L, zb, zf, 0, wl, mt, src)
            for i in range(n2):
                a = e+i*b2; pw = .2; w.slab(a, a+pw, zb, zf-.1, 0, .06, st["trim"], st["tmat"], ps); w.slab(a+b2-pw, a+b2, zb, zf-.1, 0, .06, st["trim"], st["tmat"], ps); w.rect(a, a+pw, zf-.1, zf, 0, wl, mt, src); w.rect(a+b2-pw, a+b2, zf-.1, zf, 0, wl, mt, src); shop(w, a+pw, a+b2-pw, zb, zf, st, rng)
        elif kind == "deck": zf = zb
        else:
            zs, zt = zb+1.0, min(zb+1.0+st["wh"], zf-.5); w.rect(0, L, zb, zs, 0, wl, mt, src); w.rect(0, L, zt, zf, 0, wl, mt, src); u = 0
            for i in range(nb):
                c = e+(i+.5)*bw; a, b = c-st["ww"]/2, c+st["ww"]/2; dr = front and i == nb//2; z_ = zb if dr else zs
                w.rect(u, a, zs, zt, 0, wl, mt, src)
                if dr: w.rect(a, b, zs, zt, .015, (58, 44, 36), "paint", "inferred"); w.rect(a, b, zb, zs, .015, (58, 44, 36), "paint", "inferred")
                else: window(w, a, b, zs, zt, True, st)
                u = b
            w.rect(u, L, zs, zt, 0, wl, mt, src)
    if kind == "dime" and atgrade and front and L > 7:
        n3 = 3 if L < 24 else max(3, int(L/5.6)); LS = (196, 186, 164); bw3 = min(4.6, (L-2)/n3); u0 = (L-n3*bw3)/2; w.slab(0, L, zf-.5, zf+.1, 0, .35, LS, "stone", ps); w.slab(0, L, zb-.3, zb+.9, 0, .10, LS, "stone", ps, False)
        w.rect(0, u0, zb, zf, .04, LS, "stone", ps); w.rect(L-u0, L, zb, zf, .04, LS, "stone", ps)
        for i in range(n3):
            a = u0+i*bw3; c_ = a+bw3/2; rr = bw3*.34; zc_ = zb+4.6; w.rect(a, c_-rr, zb, zf, .04, LS, "stone", ps); w.rect(c_+rr, a+bw3, zb, zf, .04, LS, "stone", ps); T_ = np.linspace(0, np.pi, 17); w.rect(c_-rr, c_+rr, zb, zc_, -.45, GL, "glass", ps)
            for t1, t2 in zip(T_[:-1], T_[1:]):
                x1, x2, y1, y2 = c_+rr*np.cos(t1), c_+rr*np.cos(t2), zc_+rr*np.sin(t1), zc_+rr*np.sin(t2); M.quad(w.p(x2, y2, .04), w.p(x1, y1, .04), w.p(x1, zf, .04), w.p(x2, zf, .04), LS, "stone", ps); M.quad(w.p(x2, zc_, -.45), w.p(x1, zc_, -.45), w.p(x1, y1, -.45), w.p(x2, y2, -.45), GL, "glass", ps); M.quad(w.p(x1, y1, -.45), w.p(x1, y1, .04), w.p(x2, y2, .04), w.p(x2, y2, -.45), LS, "stone", ps)
            for x_ in (c_-rr, c_+rr): M.quad(*[w.p(x_, *q) for q in ((zb, .04), (zb, -.45), (zc_, -.45), (zc_, .04))][::1 if x_ < c_ else -1], LS, "stone", ps)
            for x_ in (c_-rr*.33, c_+rr*.33): w.rect(x_-.05, x_+.05, zb, zc_+rr*.9, -.40, (40, 40, 38), "metal", ps)
            w.rect(c_-rr, c_+rr, zb+2.7, zb+2.85, -.39, (40, 40, 38), "metal", ps)
    fh = st["fh"]; rows = [zf+k*fh for k in range(0, 40)]; rows = [z for z in rows if z+fh <= zc+.4]
    if not rows: w.rect(0, L, zf, z1, 0, wl, mt, src)
    elif kind in ("curtain", "ribbon", "frame", "deck"):
        z_ = zf; f = dict(curtain=(.62, .1), ribbon=(1.05, .55), frame=(.45, .1), deck=(1.12, .35))[kind]
        for z in rows:
            a, b = z+f[0], z+fh-f[1]; w.rect(0, L, z_, a, 0, wl, mt, src); r = dict(curtain=.12, ribbon=.22, frame=.7, deck=.9)[kind]; w.reveal(0, L, a, b, r, wl, mt, ps)
            if kind == "deck": w.rect(0, L, a, b, -r, (26, 26, 27), "paint", ps)
            else: w.rect(0, L, a, b, -r, GL, "glass", ps)
            m = dict(curtain=hz, ribbon=1.55, frame=hz, deck=hz)[kind]; n_ = max(1, int(round(L/m)))
            for i in range(n_+1):
                u = L*i/n_; pw = dict(curtain=.05, ribbon=.04, frame=.28, deck=.32)[kind]; w.slab(max(u-pw, 0), min(u+pw, L), a, b, -r, (.05 if kind == "curtain" else -r+.05 if kind == "ribbon" else 0), wl if kind in ("frame", "deck") else (164, 166, 168) if kind == "curtain" else (60, 60, 60), "metal" if kind in ("curtain", "ribbon") else mt, ps, False if kind == "ribbon" else True)
            z_ = b
        w.rect(0, L, z_, z1, 0, wl, mt, src)
    else:
        z_ = zf; wh, ww, sl = st["wh"], min(st["ww"], bw*.72), st["sill"]
        for k, z in enumerate(rows):
            a, b = z+sl, min(z+sl+wh, z+fh-.35); w.rect(0, L, z_, a, 0, wl, mt, src); u = 0
            for i in range(nb):
                c = e+(i+.5)*bw; p, q = c-ww/2, c+ww/2; w.rect(u, p, a, b, 0, wl, mt, src); window(w, p, q, a, b, kind != "deco", st); u = q
                if kind == "punched" and st["corn"] and front: w.slab(p-.1, q+.1, b, b+.22, 0, .05, st["trim"], st["tmat"], ps)
            w.rect(u, L, a, b, 0, wl, mt, src); z_ = b
        w.rect(0, L, z_, z1, 0, wl, mt, src)
        if kind == "deco":                                                          # continuous vertical piers, buff brick, pale setback caps (2018 photo)
            for i in range(nb+1): u = e+i*bw; w.slab(max(u-.34, 0), min(u+.34, L), zf, z1, 0, .28, wl, mt, ps)
            w.slab(0, L, z1-1.5, z1+.1, 0, .34, st["trim"], "stone", ps)
    if st["corn"] and front:
        c = st["corn"]; w.slab(-.05, L+.05, z1-.75, z1-.35, 0, c*.45, st["trim"], st["tmat"], ps); w.slab(-.1, L+.1, z1-.35, z1+.08, 0, c, st["trim"], st["tmat"], ps)
        for u in np.arange(.3, L-.2, .75): w.slab(u, u+.22, z1-.62, z1-.35, c*.45, c*.9, st["trim"], st["tmat"], ps)
    else: w.slab(0, L, z1-.18, z1+.05, 0, .07, st["trim"], st["tmat"], ps, False)
    if kind == "dime" and front and L > 5 and z1-zf > 9:      # pale crown with stone tabs running down between the top windows (2018 photo)
        TN = (178, 168, 148); w.slab(0, L, z1-3.7, z1-.7, 0, .08, TN, "stone", ps)
        for i in range(nb+1): u = e+i*bw; w.slab(max(u-.42, 0), min(u+.42, L), z1-6.4, z1-3.6, 0, .11, TN, "stone", ps)
    if atgrade and front and st["store"]: w.slab(0, L, zf-.1, zf+.14, 0, .16, st["trim"], st["tmat"], ps)
DIME = 15.                 # depth of the stepped brick tower, from the lidar height step
FR = Front()
def arena(z0):
    """Arena entrance. MEASURED (2024 lidar sections): roof canopy top 15.3 m, lower canopy top 7.0 m and 0.6 m further out, clerestory top 22.4 m set back 8 m, glass about 2.4 m behind the canopy edge.
    PHOTO (2018, 2023): ten bays, white mullions, rails, a row of paired doors, deep pale fascia and dark soffit. The wordmark and sponsor signs are left off."""
    WH, GY_, SO = (216, 219, 221), (164, 169, 173), (112, 116, 120); LB = (150, 150, 140); n = len(FR.P); f = lambda q, z: (q[0], z0+z, -q[1]); K = range(n-1); arc = range(FR.door[0], FR.door[-1]+4)
    def band(r, za, zb, col, mat, src="photo", r2=None, ks=K):
        A_, B_ = FR.at(r), FR.at(r if r2 is None else r2); u = np.r_[0, np.cumsum(np.hypot(*np.diff(A_, axis=0).T))]
        for k in ks: M.quad(f(A_[k], za), f(A_[k+1], za), f(B_[k+1], zb), f(B_[k], zb), col, mat, src, (u[k], za))
    def flat(r0, r1, z, up, col, mat, src="photo", ks=K):
        A_, B_ = FR.at(r0), FR.at(r1)
        for k in ks: q = [f(A_[k], z), f(A_[k+1], z), f(B_[k+1], z), f(B_[k], z)]; M.quad(*(q if up else q[::-1]), col, mat, src)
    g_ = 2.4; band(g_, -.3, 6.0, LB, "glass"); band(g_, 7.0, 13.7, LB, "glass")
    band(-.6, 6.0, 7.0, WH, "metal", "measured"); flat(-.6, g_+.1, 7.0, True, WH, "metal", "measured"); flat(-.6, g_, 6.0, False, SO, "paint"); band(-.64, 6.0, 6.07, GY_, "metal"); band(-.64, 6.93, 7.02, GY_, "metal")
    band(-.2, 13.95, 15.3, WH, "metal", "measured"); band(-.25, 13.95, 14.05, GY_, "metal"); band(-.27, 15.12, 15.32, WH, "metal", "measured"); flat(-.27, g_+.6, 15.3, True, (176, 177, 176), "roof", "measured"); flat(g_+.6, 8.2, 15.3, True, (176, 177, 176), "roof", "measured", arc)
    A_, B_ = FR.at(-.2), FR.at(g_)
    for k in K: M.quad(f(A_[k+1], 13.95), f(A_[k], 13.95), f(B_[k], 13.6), f(B_[k+1], 13.6), SO, "paint", "photo")
    band(7.9, 15.3, 21.4, LB, "glass", ks=arc); band(7.5, 21.3, 22.4, WH, "metal", "measured", ks=arc); flat(7.5, 9.8, 22.4, True, (150, 150, 148), "roof", "measured", arc); flat(7.5, 7.9, 21.3, False, SO, "paint", ks=arc)
    for z in (17.4, 19.6): band(7.85, z-.05, z+.05, WH, "metal", "measured", ks=arc)
    for z in (2.5, 3.9, 5.2, 8.4, 9.8, 10.5, 11.9, 12.9): band(g_-.06, z-.045, z+.045, WH, "metal")
    G_, C_ = FR.at(g_), FR.at(7.9)
    for i in FR.st:
        d = -FR.n[i]; s_ = np.array([-d[1], d[0]]); q = G_[i]
        for za, zb in ((-.3, 6.0), (7.0, 13.7)): o = q-s_*.2-d*.05; M.box(f(o, za), (s_[0]*.4, 0, -s_[1]*.4), (0, zb-za, 0), (d[0]*.42, 0, -d[1]*.42), WH, "metal", "photo")
        if FR.door[0] <= i <= FR.door[-1]+4: o = C_[i]-s_*.1-d*.05; M.box(f(o, 15.3), (s_[0]*.2, 0, -s_[1]*.2), (0, 6.0, 0), (d[0]*.2, 0, -d[1]*.2), WH, "metal", "photo")
    for i in FR.door:                                       # paired glass doors with pale frames in every bay of the curve
        a, b = G_[i], G_[i+4]; Lb = np.hypot(*(b-a)); u = (b-a)/Lb; mid = G_[i+2]; d = -FR.n[i+2]; v = lambda q, w=1.: (q[0]*w, 0, -q[1]*w); lw = min(1.02, (Lb-.7)/2); zg_ = float(Gs(*mid))-z0
        for sg in (-1, 0):
            o = mid+u*(sg*(lw+.02)+.01)+d*.10
            for x_, w_, za, h_ in ((0, .1, 0, 2.38), (lw-.1, .1, 0, 2.38), (.1, lw-.2, 0, .26), (.1, lw-.2, 2.26, .12)): M.box(f(o+u*x_, zg_+za), v(u, w_), (0, h_, 0), v(d, .07), WH, "metal", "photo")
            M.quad(f(o+d*.03+u*.1, zg_+.26), f(o+d*.03+u*(lw-.1), zg_+.26), f(o+d*.03+u*(lw-.1), zg_+2.26), f(o+d*.03+u*.1, zg_+2.26), (170, 170, 158), "glass", "photo")
            h_ = lw-.2 if sg else .13; M.box(f(o+u*h_+d*.07, zg_+.85), v(u, .04), (0, .6, 0), v(d, .05), (70, 72, 74), "metal", "photo")
        for sg in (-1, 1): o = mid+u*sg*(lw+.10)-u*.06+d*.06; M.box(f(o, zg_-.1), v(u, .12), (0, 2.65, 0), v(d, .1), WH, "metal", "photo")
    return shapely.make_valid(shapely.Polygon(np.r_[FR.at(0)[FR.door[0]:FR.door[-1]+5], FR.at(9.4)[FR.door[0]:FR.door[-1]+5][::-1]]))
parts = {}; st_ = gpd.read_parquet(f"{CACHE}/osm_street.parquet").cx[E0+X0:E0+X1, N0+Y0:N0+Y1]
for r in st_.itertuples():
    t = json.loads(r.tags) if isinstance(r.tags, str) else r.tags
    if t.get("building:part") and t.get("name"): parts[t["name"]] = shapely.transform(r.geometry, lambda p: p-[E0, N0])
print({k: round(v.area) for k, v in parts.items()}); INFO = []
if __name__ == "__main__":
    cnt = dict(walls=0, front=0, party=0)
    for i, L in REG.items():
        r = B.loc[i]; g0 = float(np.median([Gs(x, y) for x, y in np.asarray(r.geometry.exterior.coords)[::3]])); H = max(h for _, h in L)-g0; st0 = spec(i, r, r.geometry.area, H); rng = np.random.default_rng(zlib.crc32(i.encode())); M.flush(); f0 = sum(len(q) for q in M.I)//3
        if i == "w317528825":
            zg = float(Gs(57.5, -1282)); zone = arena(zg); AF = json.load(open(f"{ROOT}/data/manual/arena_front.json")); EB = shapely.Polygon(AF["entrance_block"]); cut = EB.buffer(1.8); fix = lambda q: [w for w in shapely.get_parts(shapely.make_valid(q)) if w.geom_type == "Polygon" and w.area > 5]
            L = [(q, z1) for p, z1 in L for q in fix(p.difference(cut) if z1 < zg+25 else p.difference(zone.buffer(1)))]; hi = shapely.union_all([p for p, z1 in L]); n15, s15 = [shapely.Polygon(AF[k]).difference(zone).difference(hi) for k in ("level_15_north", "level_15_south")]
            L += [(q, zg+15.3) for w in (n15, s15) for q in fix(w)]+[(q, zg+22.4) for q in fix(EB.difference(zone.buffer(.05)).difference(n15.buffer(.05)).difference(s15.buffer(.05)).difference(hi.buffer(.05)))]
            rasterize([(cut, 0)], out=TOP, transform=TT); rasterize([(zone, zg+15.3)]+sorted([(q, z1) for q, z1 in L], key=lambda t: t[1]), out=TOP, transform=TT)
            dm = shapely.Polygon(parts["Renaissance Hotel"].geoms[0] if parts["Renaissance Hotel"].geom_type != "Polygon" else parts["Renaissance Hotel"]).buffer(.3); ax = np.array([-.325, .946]); ct = np.array([57., -1248.5]); half = shapely.Polygon([ct+ax*DIME+np.array([40, 13.7]), ct+ax*DIME-np.array([40, 13.7]), ct-ax*30-np.array([40, 13.7]), ct-ax*30+np.array([40, 13.7])]); dime = dm.intersection(half); L = [(q, z1) for p, z1 in L for w in ((p.intersection(dime), p.difference(dime)) if z1 > zg+23 else (p,)) for q in fix(w)]
        for p, z1 in L:
            st = st0
            if i == "w317528825":
                if abs(z1-zg-15.3) < .01: st = dict(st0, kind="tier", z0=zg)
                o = {k: v.intersection(p).area/p.area for k, v in parts.items()}
                if dime.intersection(p).area > .6*p.area: st = S(kind="dime", wall=(112, 72, 62), mat="brick", trim=(198, 186, 160), fh=3.9, bay=3.1, ww=1.5, wh=2.2, corn=.5, gf=8.4, src="photo", store=False)
                elif o.get("Renaissance Hotel", 0) > .4: st = S(wall=(138, 78, 60), mat="brick", trim=(170, 172, 174), tmat="metal", fh=3.2, bay=3.6, ww=2.1, wh=1.7, corn=.3, gf=5, src="photo")
                elif o.get("One City Center", 0) > .4: st = S(kind="curtain", wall=(128, 86, 72), mat="brick", fh=4.1, bay=1.6, gf=5.2, corn=0)
            for ri, ring in enumerate([p.exterior, *p.interiors]):
                c = np.asarray(ring.coords); c = c if bool(shapely.is_ccw(ring)) == (ri == 0) else c[::-1]      # outer rings anticlockwise, holes clockwise
                for a, b in zip(c[:-1], c[1:]):
                    Ln = float(np.hypot(*(b-a)))
                    if Ln < .05: continue
                    n = np.array([b[1]-a[1], a[0]-b[0]])/Ln; k = max(1, int(np.ceil(Ln/1.))); t = (np.arange(k)+.5)/k; q = a+(b-a)*t[:, None]; o = q+n*.75; f = q+n*4.; gz = G(o[:, 0], o[:, 1]); nr = q+n*.3; nz = np.minimum(top(o[:, 0], o[:, 1]), top(nr[:, 0], nr[:, 1])); foot = np.maximum(gz, nz); isn = nz > gz+1
                    code = np.where(isn, np.round(nz/.6), -1); cuts = [0]+[j for j in range(1, k) if code[j] != code[j-1]]+[k]; runs = [[u, v] for u, v in zip(cuts[:-1], cuts[1:])]
                    mr = []
                    for u in runs:
                        if mr and (u[1]-u[0])*Ln/k < 1.2: mr[-1][1] = u[1]
                        else: mr.append(u)
                    for u, v in mr:
                        A_, B_ = a+(b-a)*u/k, a+(b-a)*v/k; nb_ = isn[u:v].mean() > .5; zl = float(foot[u:v].min()) if nb_ else None; za, zb = (zl, zl) if nb_ else (float(G(*(A_+n*.4))), float(G(*(B_+n*.4))))
                        if z1-min(za, zb) < .3: continue
                        w = Wall(A_, B_, n); fz = top(f[u:v, 0], f[u:v, 1]); ff = G(f[u:v, 0], f[u:v, 1]); openv = np.mean(fz < min(za, zb)+1.5) > .6; mid = (A_+B_)/2+n*2; front = (not nb_) and openv and ROAD.distance(shapely.Point(mid)) < 15; party = not openv
                        cnt["walls"] += 1; cnt["front"] += front; cnt["party"] += party; facade(w, za, zb, z1, g0, st, front, not nb_, party, rng, i)
            co = [np.asarray(q.coords)[:-1] for q in [p.exterior, *p.interiors]]; P = np.concatenate(co); tr = ec.triangulate_float64(P, np.cumsum([len(q) for q in co]).astype("u4")).reshape(-1, 3).astype(int); u, v, x = P[tr[:, 0]], P[tr[:, 1]], P[tr[:, 2]]; fl = (v[:, 0]-u[:, 0])*(x[:, 1]-u[:, 1])-(v[:, 1]-u[:, 1])*(x[:, 0]-u[:, 0]) < 0; tr[fl] = tr[fl][:, [0, 2, 1]]
            M.flush(); M.add(np.c_[P[:, 0], np.full(len(P), z1), -P[:, 1]], [0, 1, 0], P, (150, 148, 143), "roof", "measured", tr)
        M.flush(); INFO.append([f0, i, "" if r["name"] != r["name"] or r["name"] is None else r["name"], round(H, 1), st0["src"]])
    a = M.arrays(); n = len(a["i"])//3; sz = lvb.pack("H_buildings", dict(parts=[part("hero2", "Buildings", "building")], info=INFO), a, f"{TILES}/H_buildings.js"); json.dump({k: None for k in REG}, open(f"{CACHE}/hero_ids.json", "w"))
    print(len(REG), "buildings", cnt, "Mtri", round(n/1e6, 2), "MB", round(sz/1e6, 1), round(time.time()-t0), "s")
