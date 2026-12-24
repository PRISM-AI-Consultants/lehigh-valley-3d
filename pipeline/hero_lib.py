"""Shared pieces for the Hamilton Street detail area."""
import numpy as np, geopandas as gpd, shapely, shapely.ops, json
from scipy import ndimage as nd
from lvconfig import *
X0, X1, Y0, Y1 = -360., 210., -1550., -1120.        # local metres (E-460000, N-4496000)
MAT = dict(paint=0, brick=1, precast=2, glass=3, asphalt=4, walk=5, metal=6, mark=7, soil=8, roof=9, stone=10, curb=11, paver=12, leaf=13, bark=14, glow=15)
SRC = dict(measured=6, inferred=5, photo=7, mapped=4)
class Mesh:
    def __init__(s): s.P, s.N, s.U, s.C, s.E, s.I, s.n = [], [], [], [], [], [], 0
    def add(s, P, N, U, col, mat, src, idx):
        P = np.asarray(P, "f4").reshape(-1, 3); k = len(P); N = np.broadcast_to(np.asarray(N, "f4"), (k, 3)); s.P.append(P); s.N.append(N); s.U.append(np.asarray(U, "f4").reshape(-1, 2) if U is not None else np.zeros((k, 2), "f4"))
        c = np.empty((k, 4), "u1"); c[:, :3] = col; c[:, 3] = MAT[mat] if isinstance(mat, str) else mat; s.C.append(c); s.E.append(np.full(k, SRC[src] if isinstance(src, str) else src, "u1")); s.I.append(np.asarray(idx, "u4").ravel()+s.n); s.n += k
    def quad(s, a, b, c, d, col, mat, src, uv=None):
        a, b, c, d = [np.asarray(v, float) for v in (a, b, c, d)]; n = np.cross(b-a, d-a); l = np.linalg.norm(n)
        if l < 1e-7: return
        if uv is None: w, h = np.linalg.norm(b-a), np.linalg.norm(d-a); uv = [(0, 0), (w, 0), (w, h), (0, h)]
        s.add([a, b, c, d], n/l, uv, col, mat, src, [0, 1, 2, 0, 2, 3])
    def box(s, o, u, v, w, col, mat, src, faces="udlrfb"):
        """o corner; u,v,w edge vectors (right handed: u x v points along w)"""
        o, u, v, w = [np.asarray(q, float) for q in (o, u, v, w)]
        F = dict(b=(o, v, u), f=(o+w, u, v), l=(o, w, v), r=(o+u, v, w), d=(o, u, w), u=(o+v, w, u))
        for k in faces: p, a, b = F[k]; s.quad(p, p+a, p+a+b, p+b, col, mat, src)
    def lathe(s, c, prof, col, mat, src, seg=20):
        """prof [(r,y)...] bottom to top around the vertical axis at c=(x,y,z)"""
        a = np.linspace(0, 2*np.pi, seg+1); prof = np.asarray(prof, float); ca, sa = np.cos(a), np.sin(a)
        for (r0, y0), (r1, y1) in zip(prof[:-1], prof[1:]):
            if abs(r0-r1)+abs(y0-y1) < 1e-6: continue
            P = np.concatenate([np.c_[c[0]+r0*ca, np.full(seg+1, c[1]+y0), c[2]+r0*sa], np.c_[c[0]+r1*ca, np.full(seg+1, c[1]+y1), c[2]+r1*sa]]); l = np.hypot(r1-r0, y1-y0); n = np.c_[ca*(y1-y0)/l, np.full(seg+1, (r0-r1)/l), sa*(y1-y0)/l]
            i = np.arange(seg); s.add(P, np.concatenate([n, n]), np.concatenate([np.c_[a*max(r0, .3), np.full(seg+1, y0)], np.c_[a*max(r1, .3), np.full(seg+1, y1)]]), col, mat, src, np.c_[i, i+seg+1, i+1, i+1, i+seg+1, i+seg+2])
    def tube(s, a, b, ra, rb, col, mat, src, seg=8):
        a, b = np.asarray(a, float), np.asarray(b, float); d = b-a; L = np.linalg.norm(d)
        if L < 1e-6: return
        d /= L; q = np.array([1, 0, 0]) if abs(d[1]) > .9 else np.array([0, 1, 0]); u = np.cross(q, d); u /= np.linalg.norm(u); v = np.cross(d, u); t = np.linspace(0, 2*np.pi, seg+1); n = np.cos(t)[:, None]*u+np.sin(t)[:, None]*v; i = np.arange(seg)
        s.add(np.concatenate([a+n*ra, b+n*rb]), np.concatenate([n, n]), np.concatenate([np.c_[t*ra, np.zeros(seg+1)], np.c_[t*ra, np.full(seg+1, L)]]), col, mat, src, np.c_[i, i+1, i+seg+1, i+1, i+seg+2, i+seg+1])
    def ball(s, c, r, col, mat, src, sy=1., n=10): s.lathe(c, [(r*np.sin(t), -r*np.cos(t)*sy) for t in np.linspace(0.001, np.pi-.001, n//2+3)], col, mat, src, n)
    def arrays(s):
        N = np.concatenate(s.N); n4 = np.zeros((len(N), 4), "i1"); n4[:, :3] = np.round(np.clip(N, -1, 1)*127); return dict(p=np.concatenate(s.P).ravel(), n=n4.ravel(), u=np.concatenate(s.U).ravel(), c=np.concatenate(s.C).ravel(), e=np.concatenate(s.E), i=np.concatenate(s.I))
class Front:
    """The arena entrance as one swept edge: exposed canopy line from data/manual/arena_front.json; at(r) is the same line r metres further in."""
    def __init__(s):
        J = json.load(open(f"{ROOT}/data/manual/arena_front.json")); A = np.array(J["canopy_edge"]); q, m, e = A[0], A[2], A[-1]; D = 2*(q[0]*(m[1]-e[1])+m[0]*(e[1]-q[1])+e[0]*(q[1]-m[1])); s2 = lambda v: v@v
        O = np.array([(s2(q)*(m[1]-e[1])+s2(m)*(e[1]-q[1])+s2(e)*(q[1]-m[1]))/D, (s2(q)*(e[0]-m[0])+s2(m)*(q[0]-e[0])+s2(e)*(m[0]-q[0]))/D]); R = np.hypot(*(q-O)); t = [np.arctan2(*(v-O)[::-1]) % (2*np.pi) for v in (q, e)]
        arc = [O+R*np.array([np.cos(a), np.sin(a)]) for a in np.linspace(*t, 41)]; lin = lambda a, b: (n := max(1, int(round(np.hypot(*(np.subtract(b, a)))/2.9))), [np.asarray(a)+(np.subtract(b, a))*k/n for k in range(n)])[1]
        a0, a1, b1 = (36., -1296.5), (43.5, -1298.3), (58.6, -1250.5); L = lin(a0, a1)+lin(a1, arc[0]); s.st = list(range(len(L)+1))+[len(L)+4*k for k in range(1, 11)]; s.door = [len(L)+4*k for k in range(10)]; L += arc[:-1]; k0 = len(L); T = lin(arc[-1], b1); L += T+[np.array(b1)]; s.st += list(range(k0+1, len(L))); s.P = np.array(L)
        d = np.diff(s.P, axis=0); d /= np.hypot(*d.T)[:, None]; n = np.c_[-d[:, 1], d[:, 0]]; a, b = np.r_[n[:1], n], np.r_[n, n[-1:]]; v = a+b; v /= np.hypot(*v.T)[:, None]; s.m = v/np.maximum((v*a).sum(1), .5)[:, None]; s.n = v
    def at(s, r): return s.P+s.m*r
    def zone(s, r0, r1): return shapely.make_valid(shapely.Polygon(np.r_[s.at(r0), s.at(r1)[::-1]]))
ATTR = [["position", "p", 3, 0], ["normal", "n", 4, 1], ["uv", "u", 2, 0], ["col", "c", 4, 0], ["ev", "e", 1, 0]]
def part(mesh_name, name, layer, prefix="", **k): return dict(attrs=[[a, prefix+b, c, d] for a, b, c, d in ATTR], index=prefix+"i", mat=mesh_name, name=name, layer=layer, **k)
def strip(): return np.load(f"{CACHE}/hero_strip.npy", mmap_mode="r")
def bldg():
    b = gpd.read_parquet(f"{CACHE}/buildings_all.parquet").cx[E0+X0-40:E0+X1+40, N0+Y0-40:N0+Y1+40].copy(); b["geometry"] = b.geometry.translate(-E0, -N0); return b.set_index("osm_id")
class Grid:
    """bilinear sampler on a north-up raster in local metres"""
    def __init__(s, a, x0, y1, r): s.a, s.x0, s.y1, s.r = a, x0, y1, r
    def __call__(s, x, y):
        x, y = np.asarray(x, float), np.asarray(y, float); v = nd.map_coordinates(s.a, [np.atleast_1d((s.y1-y)/s.r-.5), np.atleast_1d((x-s.x0)/s.r-.5)], order=1, mode="nearest"); return v if x.ndim else float(v[0])
