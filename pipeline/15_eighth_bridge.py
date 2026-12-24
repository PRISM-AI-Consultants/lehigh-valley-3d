"""Eighth Street Bridge (Albertus L. Meyers Bridge), OSM way 96567354, as a manual landmark. -> .cache/eighth_bridge.npz, data/eighth_bridge.json
MEASURED, 2024 USGS lidar: deck line, centreline, width between rails, rail top, lamp positions and height. Pier stations follow the measured lamp stations, checked against pier returns.
PHOTO (HAER 1997 overview, public domain; 2007 view, public domain): round arches on twin ribs, small arcade under the deck, buttress piers, lamp obelisks, cream concrete.
South piers follow 2024 returns under the deck. INFERRED: north approach piers, arch rise, rib and pier thickness, arcade spacing, everything past the end of the 2024 survey tile (station 539)."""
import json, numpy as np, shapely, laspy, os; from mapbox_earcut import triangulate_float64; from pyproj import Transformer
from lvconfig import *; import terrain as TR
ID = "96567354"; L = shapely.LineString([[460050.3, 4494327.3], [460062.2, 4494294.6], [460079.1, 4494248.6], [460091.6, 4494215.0], [460118.1, 4494137.9], [460153.8, 4494023.1], [460183.6, 4493921.6], [460201.1, 4493865.1], [460219.0, 4493807.2], [460231.8, 4493765.1]])
at = lambda q: shapely.get_coordinates(shapely.line_interpolate_point(L, q))
def lidar():
    l = laspy.read(f"{CACHE}/d24/USGS_LPC_PA_AllentownOrthoLidar_D24_466001CA.laz"); c = np.asarray(l.classification); E, N = Transformer.from_crs("EPSG:2272", CRS, always_xy=True).transform(np.asarray(l.x), np.asarray(l.y)); z = np.asarray(l.z)*1200/3937
    m = (E > 460020) & (E < 460260) & (N < 4494350); return E[m], N[m], z[m], c[m]
def measure():
    E, N, z, c = lidar(); s0 = shapely.line_locate_point(L, shapely.points(E, N)); a = at(s0); t = at(np.minimum(s0+.5, L.length))-at(np.maximum(s0-.5, 0)); t /= np.hypot(*t.T)[:, None]; o = (E-a[:, 0])*-t[:, 1]+(N-a[:, 1])*t[:, 0]; k = abs(o) < 16; E, N, z, c, s0, o = [v[k] for v in (E, N, z, c, s0, o)]
    P = np.polyfit(s0[c == 17], z[c == 17], 2); h = z-np.polyval(P, s0); q = (h > 2.) & (h < 2.7) & (abs(o) < 14); C, W = [], []
    for x in np.arange(50, 535, 10):
        if 425 < x < 455: continue
        v = o[q & (abs(s0-x) < 4)]; w, e = v[v < -4], v[v > 1]
        if len(w) > 8 and len(e) > 8: a_, b_ = np.median(w), np.median(e); W.append(b_-a_); p = at(x)[0]; d = at(x+.5)[0]-at(x-.5)[0]; d /= np.hypot(*d); C.append(p+np.array([-d[1], d[0]])*(a_+b_)/2)
    C = np.array(C); m = C.mean(0); u = np.linalg.svd(C-m, full_matrices=False)[2][0]; u = u if u[1] < 0 else -u; n = np.array([-u[1], u[0]]); x = (C-m)@u; F = np.polyfit(x, (C-m)@n, 2); r = (C-m)@n-np.polyval(F, x)     # smooth centreline
    X = (np.c_[E, N]-m)@u; O = (np.c_[E, N]-m)@n-np.polyval(F, X); D = np.polyfit(X[c == 17], z[c == 17], 2); H = z-np.polyval(D, X); g = (H > 3.2) & (H < 6.6) & (abs(abs(O)-7.2) < 1.1) & (c != 2) & (c != 5); hh, e = np.histogram(X[g & ((X < x[0]+20) | (abs(X) > 0))], np.arange(X.min(), X.max(), 1.))
    return dict(m=m, u=u, n=n, F=F, D=D, W=float(np.median(W)), x=X, o=O, h=H, c=c, resid=float(np.sqrt(np.mean(r**2))), deck_rmse=float(np.sqrt(np.mean((z[c == 17]-np.polyval(D, X[c == 17]))**2))), lamp=(e[:-1]+.5, hh))
M = measure(); m, u, n, F, D = M["m"], M["u"], M["n"], M["F"], M["D"]; org = (at(0)[0]-m)@u; end = (at(L.length)[0]-m)@u; HW = M["W"]/2+.25
e, hh = M["lamp"]; best = max(((sum(hh[np.argmin(abs(e-(a+k*p)))-1:np.argmin(abs(e-(a+k*p)))+2].clip(0, 25).sum() for k in range(9)), a, p) for p in np.arange(40.6, 41.9, .05) for a in np.arange(org+72, org+79, .25)))    # lamp rhythm
PITCH, S0 = float(best[2]), float(best[1]); 
_x, _o, _h = M["x"], M["o"], M["h"]; _q = (_h > 4.2) & (_h < 6.5) & (abs(abs(_o)-HW) < .8); PITCH, S0 = [float(v) for v in np.polyfit(range(10), [np.median(_x[_q & (abs(_x-S0-k*PITCH) < 3)]) for k in range(10)], 1)]      # refine on lamp shaft returns
main = [S0+k*PITCH for k in range(10)]; north = [S0-PITCH/2, S0-PITCH]; south = [org+q for q in (469.5, 489.5, 498.5, 517.5)]; WALL = org+529; HARR = (org+562, org+586)      # south piers read from returns under the deck; Harrison Street passes under at station 574
deck = lambda x: np.polyval(D, x)
def W3(x, o, y): p = m+u*x+n*(np.polyval(F, x)+o); return (p[0]-E0, y, N0-p[1])
V, C, I = [], [], []; CONC, SHADE, ROAD, WALK, IRON = (196, 180, 146), (172, 158, 130), (92, 91, 89), (158, 153, 142), (70, 72, 72)
def face(P, T, col, s): b = len(V); V.extend(P); C.extend([(*col, s)]*len(P)); I.extend([b+i for i in T])
def quad(a, b, c, d, col, s): face([a, b, c, d], [0, 1, 2, 0, 2, 3], col, s)
def box(x0, x1, o0, o1, yb, yt, col, s, tilt=True):
    f = (lambda x, y: y+deck(x)) if tilt else (lambda x, y: y); g = lambda x, o, y: W3(x, o, f(x, y)); a, b, c, d = (x0, o0), (x1, o0), (x1, o1), (x0, o1)
    quad(g(*a, yt), g(*b, yt), g(*c, yt), g(*d, yt), col, s); quad(g(*d, yb), g(*c, yb), g(*b, yb), g(*a, yb), col, s)
    for p, q in ((a, b), (b, c), (c, d), (d, a)): quad(g(*p, yb), g(*q, yb), g(*q, yt), g(*p, yt), col, s)
def rib(P, holes, o0, o1, ins):
    """Vertical plate in station and height, thickness o0..o1. P and holes are lists of (x, y absolute)."""
    R = [np.array(P)]+[np.array(h) for h in holes]; A = np.concatenate(R); T = triangulate_float64(A, np.cumsum([len(r) for r in R]).astype("u4")).reshape(-1, 3).astype(int); a, b, c = A[T[:, 0]], A[T[:, 1]], A[T[:, 2]]; w = (b[:, 0]-a[:, 0])*(c[:, 1]-a[:, 1])-(b[:, 1]-a[:, 1])*(c[:, 0]-a[:, 0]) < 0; T[w] = T[w][:, ::-1]
    face([W3(x, o1, y) for x, y in A], T[:, ::-1].ravel().tolist(), CONC, 7); face([W3(x, o0, y) for x, y in A], T.ravel().tolist(), CONC, 7)
    for j, r in enumerate(R):
        s = sum(r[i][0]*r[(i+1) % len(r)][1]-r[(i+1) % len(r)][0]*r[i][1] for i in range(len(r))); r = r if (s > 0) == (j == 0) else r[::-1]
        for i in range(len(r)): p, q = r[i], r[(i+1) % len(r)]; quad(W3(*[p[0], o1, p[1]]), W3(*[q[0], o1, q[1]]), W3(*[q[0], o0, q[1]]), W3(*[p[0], o0, p[1]]), SHADE, 7)
gnd = lambda x: float(TR.zbest(np.array([(m+u*x+n*np.polyval(F, x))[0]]), np.array([(m+u*x+n*np.polyval(F, x))[1]]))[0])
def span(a, b, pw, rise, crown, arcade=True):
    """One arch bay between pier faces: round intrados, arcade of small openings under the deck."""
    xa, xb = a+pw/2, b-pw/2; mid, R = (xa+xb)/2, (xb-xa)/2; th = np.linspace(np.pi, 0, 33); yc = deck(mid)-crown-rise; arc = [(mid+R*np.cos(t), yc+rise*np.sin(t)) for t in th]; g0, g1 = gnd(xa)-1, gnd(xb)-1
    lo = min(yc, max(g0, g1)); P = [(xa, yc), *arc[1:-1], (xb, yc)]; P = [p for p in P]; P += [(xb, deck(xb)-.9), (xa, deck(xa)-.9)]; k = max(3, int(round((xb-xa)/4.0))); st = (xb-xa)/k; ho = []
    for i in range(k if arcade else 0):
        cx = xa+(i+.5)*st; r = st*.5-.55; top = deck(cx)-1.25; base = max(deck(cx)-3.5, yc+rise*np.sqrt(max(0, 1-((cx+np.sign(cx-mid)*-r-mid)/R)**2))+.55) if abs(cx-mid) < R else deck(cx)-3.5; base = max(base, yc+rise*np.sqrt(max(0, 1-(max(0, abs(cx-mid)-r)/R)**2))+.55)
        if top-r-base > .15: ho.append([(cx-r, base), (cx+r, base), *[(cx+r*np.cos(t), top-r+r*np.sin(t)) for t in np.linspace(0, np.pi, 9)]])
    for o0, o1 in ((-HW+.35, -HW+3.6), (HW-3.6, HW-.35)): rib(P, ho, o0, o1, 0)
    for q in (.25, .5, .75): x = xa+(xb-xa)*q; y = yc+rise*np.sin(np.arccos((x-mid)/R)); box(x-.35, x+.35, -HW+3.6, HW-3.6, y+.4, min(y+1.6, deck(x)-.9), SHADE, 5, False)      # cross struts between ribs
def pier(x, w, lamp):
    g = min(gnd(x-w/2), gnd(x+w/2))-1.5
    for o0, o1 in ((-HW-.45, -HW+3.9), (HW-3.9, HW+.45)): box(x-w/2, x+w/2, o0, o1, g, deck(x)-.35, CONC, 7, False)
    box(x-w/2+.5, x+w/2-.5, -HW+3.8, HW-3.8, g, deck(x)-.9, SHADE, 5, False); box(x-w/2-.35, x+w/2+.35, -HW-.65, HW+.65, g, g+2.4, SHADE, 5, False)
    if lamp:
        for sg in (-1, 1):
            c = sg*(HW+.02); box(x-.55, x+.55, c-.4, c+.4, -.4, 1.55, CONC, 7)
            for y0, y1, r in ((1.55, 5.0, .26), (5.0, 6.05, .20), (6.05, 6.3, .30)): box(x-r, x+r, c-r, c+r, y0, y1, CONC, 6)
lo, hi = org, end; X = np.arange(lo, hi+.1, 6.); X[-1] = hi
for a, b in zip(X[:-1], X[1:]):
    s = 6 if b < org+539 else 5
    for o0, o1, y0, y1, col in ((-HW+2.2, HW-2.2, 0, 0, ROAD), (-HW, -HW+2.2, .16, .16, WALK), (HW-2.2, HW, .16, .16, WALK)): quad(W3(a, o0, deck(a)+y0), W3(b, o0, deck(b)+y0), W3(b, o1, deck(b)+y1), W3(a, o1, deck(a)+y1), col, s)
    for sg in (-1, 1): o = sg*(HW-2.2); q = [W3(a, o, deck(a)), W3(b, o, deck(b)), W3(b, o, deck(b)+.16), W3(a, o, deck(a)+.16)]; quad(*(q if sg > 0 else q[::-1])[::-1], WALK, s)
    box(a, b, -HW-.3, HW+.3, -.9, -.03, CONC, 7)
    for sg in (-1, 1): o = sg*HW; box(a, b, o-.16, o+.16, .16, 1.08, CONC, s); box(a, b, o-.24, o+.24, 1.08, 1.27, CONC, s); box(a, b, o-.05, o+.05, 2.32, 2.4, IRON, s); [box(x-.04, x+.04, o-.04, o+.04, 1.27, 2.32, IRON, s) for x in (a+1.5, a+4.5)]
for k in range(9): span(main[k], main[k+1], 4.4, (PITCH-4.4)/2, 4.4)
for x in main: pier(x, 4.4, True)
Q = [*north[::-1], main[0]]; R_ = [main[-1], *south, WALL]
for q in (Q, R_):
    for a, b in zip(q[:-1], q[1:]): span(a, b, 2.4, min(5.2, (b-a)*.4), 3.4, b-a > 12)
for i, x in enumerate(north): pier(x, 2.4, i == 1)
for x in R_[1:]: pier(x, 2.4, abs(x-org-489.5) < 1)
span(*HARR, 1.2, 4.2, 1.7, False)
for a, b in ((org, north[-1]), (WALL, HARR[0]+.6), (HARR[1]-.6, end)):          # solid approach walls, only where the deck stands above ground
    for x in np.arange(a, b, 4.): y = min(x+4, b); g = min(gnd(x), gnd(y))-1; (deck(x)-.9 > g) and box(x, y, -HW+.2, HW-.2, g, min(deck(x), deck(y))-.9, CONC, 5, False)
V, C, I = np.array(V, "f4"), np.array(C, "u1"), np.array(I, "u4"); np.savez_compressed(f"{CACHE}/eighth_bridge.npz", p=V, c=C, i=I)
# independent look: returns well below the deck, near the outer faces, should fall on piers
x, o, h, c = M["x"], M["o"], M["h"], M["c"]; k = (h < -4) & (h > -9) & (c == 1) & (abs(o) < HW+.8) & (x > main[-1]+6) & (x < org+526); ps = np.array(south); d = np.abs(x[k][:, None]-ps[None]).min(1)
foot = shapely.LineString([m+u*q+n*np.polyval(F, q) for q in np.linspace(org, end, 40)]).buffer(HW+.5, cap_style=2)
lt = [(round(q-org, 1), int(hh[(abs(e-q) < 1.6)].sum())) for q in main]
J = dict(id=ID, name="Eighth Street Bridge (Albertus L. Meyers Bridge)", length_m=round(end-org, 1), rail_to_rail_m=round(M["W"], 2), deck_fit_rmse_m=round(M["deck_rmse"], 3), centreline_fit_rmse_m=round(M["resid"], 3), osm_centreline_offset_m=round(float(max(L.distance(shapely.Point(m+u*q+n*np.polyval(F, q))) for q in np.linspace(org+40, org+530, 50))), 2), pier_pitch_m=round(PITCH, 2), main_arches=9, lamp_returns_at_main_piers=lt, pier_stations_m=[round(q-org, 1) for q in sorted([*north, *main, *south])], below_deck_returns=dict(n=int(k.sum()), median_distance_to_pier_centre_m=round(float(np.median(d)), 2) if k.any() else None), max_height_above_ground_m=round(max(deck(q)-gnd(q) for q in np.linspace(org, end, 120)), 1), footprint=[[round(a, 2), round(b, 2)] for a, b in foot.exterior.coords])
J = json.loads(json.dumps(J, default=float)); json.dump(J, open(f"{DATA}/eighth_bridge.json", "w"), indent=1); print({k: v for k, v in J.items() if k != "footprint"}, "tris", len(I)//3)
