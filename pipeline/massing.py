"""Measured stepped roofs. A roof height raster is sampled in the building's own axes, split into flat levels, and turned into clean shared-edge polygons."""
import numpy as np, shapely, json, os
from scipy import ndimage as nd
from rasterio.features import shapes
from affine import Affine
from functools import lru_cache
from lvconfig import *
@lru_cache(None)
def d24():
    f = f"{CACHE}/d24.json"
    return (np.load(f"{CACHE}/d24_top.npy", mmap_mode="r"), json.load(open(f))) if os.path.exists(f) else (None, None)
def axes(q):
    c = np.asarray(q.minimum_rotated_rectangle.exterior.coords); d = np.hypot(*(c[1:3]-c[:2]).T); u = (c[1]-c[0])/d[0] if d[0] >= d[1] else (c[2]-c[1])/d[1]
    return u, np.array([-u[1], u[0]])
def frame(q, res, pad=2):
    """grid of cell centres in the building's rotated frame -> (E, N, inside, affine from (col,row) to world)"""
    u, w = axes(q); P = shapely.get_coordinates(q); a, b = P@u, P@w; a0, b0 = a.min()-pad*res, b.min()-pad*res; nc, nr = int((a.max()-a0)/res)+pad+1, int((b.max()-b0)/res)+pad+1
    J, I = np.meshgrid(np.arange(nc)+.5, np.arange(nr)+.5); A = a0+J*res; B = b0+I*res; E, N = A*u[0]+B*w[0], A*u[1]+B*w[1]
    T = Affine(u[0]*res, w[0]*res, a0*u[0]+b0*w[0], u[1]*res, w[1]*res, a0*u[1]+b0*w[1]); return E, N, shapely.contains_xy(q, E, N), T
def sample_d24(E, N):
    top, m = d24()
    if top is None: return None
    j = ((E-m["x0"])/m["res"]).astype(int); i = ((m["y1"]-N)/m["res"]).astype(int); ok = (i >= 0) & (j >= 0) & (i < m["H"]) & (j < m["W"]); z = np.full(E.shape, np.nan, "f4"); z[ok] = top[i[ok], j[ok]]; return z
def bin_points(q, res, X, Y, Z):
    E, N, ins, T = frame(q, res); iT = ~T; c, r = iT*(X, Y); r = np.floor(r).astype(int); c = np.floor(c).astype(int); z = np.full(E.shape, np.nan, "f4"); ok = (r >= 0) & (c >= 0) & (r < z.shape[0]) & (c < z.shape[1])
    if ok.any(): t = np.full(z.size, -1e9, "f4"); np.maximum.at(t, r[ok]*z.shape[1]+c[ok], Z[ok]); z = np.where(t > -1e8, t, np.nan).reshape(z.shape)
    return E, N, ins, T, z
def levels(z, ins, res, sep=2.2, mina=12., simp=.6, q=None, T=None):
    """-> [(polygon, z)] covering q, or None when there is too little evidence"""
    v = np.isfinite(z) & ins; na = ins.sum()
    if v.sum() < 12 or v.sum() < .3*na: return None
    idx = nd.distance_transform_edt(~v, return_distances=False, return_indices=True); f = nd.median_filter(z[tuple(idx)], 3); h = f[ins]
    lo, hi = h.min(), h.max(); b = np.arange(lo-1, hi+1.3, .3); cnt = nd.gaussian_filter1d(np.histogram(h, b)[0].astype(float), 1.6); need = max(mina, min(.012*na*res*res, 60.))/res/res; ctr = (b[1:]+b[:-1])/2
    pk = []
    for i in np.argsort(-cnt):
        if cnt[i] <= 0: break
        if all(abs(ctr[i]-p) >= sep for p in pk) and cnt[max(i-3, 0):i+4].sum() >= need*.6: pk.append(ctr[i])
        if len(pk) >= 14: break
    if not pk: pk = [float(np.median(h))]
    pk = np.sort(pk); lab = np.abs(f[..., None]-pk).argmin(-1)
    for _ in range(3):                                                             # majority filter, then absorb crumbs
        s = np.stack([nd.uniform_filter((lab == k).astype("f4"), 3 if res >= 1 else 5) for k in range(len(pk))]); lab = s.argmax(0)
    for k in range(len(pk)):
        c, n = nd.label((lab == k) & ins)
        if n:
            sz = nd.sum_labels(np.ones_like(c), c, np.arange(1, n+1)); bad = np.isin(c, 1+np.flatnonzero(sz < need))
            if bad.any(): lab[bad] = -1
    if (lab < 0).any(): i2 = nd.distance_transform_edt((lab < 0) | ~ins, return_distances=False, return_indices=True); lab = np.where((lab < 0) | ~ins, lab[tuple(i2)], lab)
    if (lab < 0).any(): return None
    P = [(shapely.geometry.shape(g), int(k)) for g, k in shapes(lab.astype("int16"), transform=T, connectivity=4)]
    if len(P) > 1:
        g = shapely.coverage_simplify(np.array([p for p, _ in P]), simp*2.2); P = list(zip(g, [k for _, k in P]))
    out = []
    for p, k in P:
        r = shapely.make_valid(p).intersection(q)
        for s in getattr(r, "geoms", [r]):
            if s.geom_type == "Polygon" and s.area > max(2., .3*mina):
                m = (lab == k) & ins & v & shapely.contains_xy(s, *(T*tuple(np.meshgrid(np.arange(lab.shape[1])+.5, np.arange(lab.shape[0])+.5)))); out.append((s, float(np.median(z[m])) if m.sum() > 3 else float(pk[k])))
    return out or None
