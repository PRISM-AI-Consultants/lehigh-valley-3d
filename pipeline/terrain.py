"""Terrain sampling shared by every builder. grid() returns the exact vertex heights the viewer draws."""
import numpy as np, rasterio, os
from functools import lru_cache
from lvconfig import *
@lru_cache(None)
def dem10():
    with rasterio.open(f"{DATA}/dem_10m_utm18n_navd88.tif") as s: return s.read(1), s.transform
@lru_cache(None)
def dem1():
    """1 m lidar DEM mosaic windows for the core cities, list of (array, x0, ytop, res); empty until 09 has run."""
    out = []
    for n in ("dem1m_abe.tif", "dem1m_easton.tif"):
        f = f"{CACHE}/{n}"
        if os.path.exists(f):
            with rasterio.open(f) as s: out.append((s.read(1), s.transform.c, s.transform.f, s.transform.a))
    return out
def bil(a, x0, yt, r, X, Y):
    c = (np.asarray(X)-x0)/r-.5; q = (yt-np.asarray(Y))/r-.5
    c = np.clip(c, 0, a.shape[1]-1.001); q = np.clip(q, 0, a.shape[0]-1.001); i = q.astype(int); j = c.astype(int); f = q-i; g = c-j
    return (a[i, j]*(1-g)+a[i, j+1]*g)*(1-f)+(a[i+1, j]*(1-g)+a[i+1, j+1]*g)*f
def z10(X, Y): a, t = dem10(); return bil(a, t.c, t.f, t.a, X, Y)
def zbest(X, Y):
    z = z10(X, Y); X = np.asarray(X); Y = np.asarray(Y)
    for a, x0, yt, r in dem1():
        m = (X >= x0+1) & (X <= x0+a.shape[1]*r-1) & (Y <= yt-1) & (Y >= yt-a.shape[0]*r+1)
        if m.any():
            v = bil(a, x0, yt, r, X[m], Y[m]); ok = np.isfinite(v) & (v > -50); zz = z[m]; zz[ok] = v[ok]; z[m] = zz
    return z
def grid(level, x, y, pad=0):
    """pad=1 adds a one-post margin so neighbouring tiles share identical edge normals."""
    s, st = SIZES[level], GSTEP[level]; n = s//st+1
    X, Y = np.meshgrid(x+np.arange(-pad, n+pad)*st, y+s-np.arange(-pad, n+pad)*st)      # row 0 = north edge
    return (zbest if level == 2 else z10)(X.astype(float), Y.astype(float)).astype("f4")
def ztri(g, level, x, y, X, Y):
    """Height on the drawn triangles (diagonal NW-SE split i.e. a,c,b / b,c,d)."""
    st = GSTEP[level]; c = np.clip((X-x)/st, 0, g.shape[1]-1.0001); r = np.clip((y+SIZES[level]-Y)/st, 0, g.shape[0]-1.0001)
    j = c.astype(int); i = r.astype(int); u = c-j; v = r-i; a, b, cc, d = g[i, j], g[i, j+1], g[i+1, j], g[i+1, j+1]
    return np.where(u+v <= 1, a+(b-a)*u+(cc-a)*v, d+(cc-d)*(1-u)+(b-d)*(1-v))
