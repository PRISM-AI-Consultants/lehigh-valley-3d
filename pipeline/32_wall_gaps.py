"""Look for see-through slits: from 12 points on the guided walk, cast level and upward rays; a first hit on the back of a wall means a missing face."""
import json, numpy as np, importlib, collections, concurrent.futures as cf; from lvconfig import *; C = importlib.import_module("30_check_tiles")
m, a = C.unpack(f"{TILES}/H_buildings.js"); P = a["p"].reshape(-1, 3).astype("f8"); T = a["i"].reshape(-1, 3); I = m["info"]; st = np.array([v[0] for v in I]); A, E1, E2 = P[T[:, 0]], P[T[:, 1]]-P[T[:, 0]], P[T[:, 2]]-P[T[:, 0]]; N = np.cross(E1, E2); W = json.load(open(f"{ROOT}/data/walk_path.json"))
def cast(o):
    c = collections.Counter(); hits = 0; s = o-A; Q = np.cross(s, E1); e2q = (E2*Q).sum(1); sn = (s*N).sum(1)
    for az in np.linspace(0, 2*np.pi, 360, endpoint=False):
        for el in (.12, .3):
            d = np.array([np.cos(az)*np.cos(el), np.sin(el), np.sin(az)*np.cos(el)]); h = np.cross(d, E2); q = (E1*h).sum(1); ok = np.abs(q) > 1e-9; iq = 1/np.where(ok, q, 1); u = (s*h).sum(1)*iq; v = (Q@d)*iq; t = e2q*iq; g = np.flatnonzero(ok & (u >= 0) & (v >= 0) & (u+v <= 1) & (t > .05))
            if len(g):
                j = g[t[g].argmin()]; hits += 1
                if N[j]@d > 1e-6: c[I[np.searchsorted(st, j, "right")-1][1]] += 1
    return hits, c
if __name__ == "__main__":
    p = np.array(W, "f8"); k = np.linspace(0, len(p)-1, 12).astype(int); O = [np.array([p[i][0]-460000, 114., 4496000-p[i][1]]) for i in k]
    with cf.ProcessPoolExecutor(6) as ex: R = list(ex.map(cast, O))
    tot = sum(r[0] for r in R); c = sum((r[1] for r in R), collections.Counter()); print("rays that hit", tot, "back faces first", sum(c.values()), dict(c.most_common(8)))
