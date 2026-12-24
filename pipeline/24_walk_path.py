"""Guided sidewalk route from Center Square to the PPL Building: cheapest path over the walk grid (sidewalks cheap, road only at crossings). -> data/walk_path.json"""
from hero_lib import *; import heapq
W = np.load(f"{CACHE}/hero_walk.npy"); S = .6; g = np.load(f"{CACHE}/hero_ground.npz"); hc = json.load(open(f"{ROOT}/data/manual/hamilton_curbs.json")); w2 = np.array(hc["west"])/np.hypot(*hc["west"]); n2 = np.array([w2[1], -w2[0]]); n2 = n2 if n2[1] > 0 else -n2; O = np.array(hc["origin"])-[E0, N0]
bl = W == 2
for o in json.load(open(f"{ROOT}/data/hamilton_street_objects.json")):
    if o["kind"] in ("pole", "tree"): i, j = int((Y1-(o["y"]-N0))/S), int((o["x"]-E0-X0)/S); bl[max(i-0, 0):i+1, max(j-0, 0):j+1] = 1
d = nd.distance_transform_edt(~bl)*S; cost = np.where(d < .45, np.inf, 1+4*np.exp(-(d-.45)/.5)); ii, jj = np.indices(W.shape); X = X0+(jj+.5)*S; Y = Y1-(ii+.5)*S; s = (X-O[0])*w2[0]+(Y-O[1])*w2[1]; t = (X-O[0])*n2[0]+(Y-O[1])*n2[1]
z7 = [shapely.LineString([(76.3, -1290.8), (81.7, -1304.8)]).buffer(1.9)]; cx = shapely.contains_xy(z7[0], X, Y); road = W == 1; side = (s > 5) & (s < 330) & (abs(t) > 12.5) & ~((s > 0) & (s < 40)); cost = cost+np.where(road & ~cx, 9, 0)+np.where(side, 5, 0)
def route(a, b):
    f = lambda p: (int((Y1-p[1])/S), int((p[0]-X0)/S)); a, b = f(a), f(b); D = {a: 0}; P = {}; Q = [(0, a)]
    while Q:
        c, u = heapq.heappop(Q)
        if u == b: break
        if c > D[u]: continue
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                v = u[0]+di, u[1]+dj
                if (di or dj) and 0 <= v[0] < W.shape[0] and 0 <= v[1] < W.shape[1] and np.isfinite(cost[v]):
                    k = c+np.hypot(di, dj)*cost[v]
                    if k < D.get(v, 1e18): D[v] = k; P[v] = u; heapq.heappush(Q, (k, v))
    r = [b]
    while r[-1] != a: r.append(P[r[-1]])
    return np.array([(X[q], Y[q]) for q in r[::-1]])
at = lambda s_, t_: O+w2*s_+n2*t_
pts = [(84.5, -1311.), (81.4, -1305.6), (76.6, -1290.8), at(60, 6.5), at(300, 7.8)]
snap = lambda p: (lambda k: (X.ravel()[k], Y.ravel()[k]))(np.argmin(np.where(np.isfinite(cost), np.hypot(X-p[0], Y-p[1]), 1e9)+(d < .6)*1.)); pts = [snap(p) for p in pts]
R = np.concatenate([route(a, b)[(i > 0):] for i, (a, b) in enumerate(zip(pts[:-1], pts[1:]))]); u = np.r_[0, np.cumsum(np.hypot(*np.diff(R, axis=0).T))]; q = np.arange(0, u[-1], .5); C = np.c_[np.interp(q, u, R[:, 0]), np.interp(q, u, R[:, 1])]; sm = np.c_[[nd.gaussian_filter1d(C[:, k], 3, mode="nearest") for k in (0, 1)]].T; f = lambda p: d[((Y1-p[:, 1])/S).astype(int), ((p[:, 0]-X0)/S).astype(int)]
bad = f(sm) < .45; sm[bad] = C[bad]; onr = W[((Y1-sm[:, 1])/S).astype(int), ((sm[:, 0]-X0)/S).astype(int)] == 1; json.dump([[round(a+E0, 2), round(b+N0, 2)] for a, b in sm[::3]], open(f"{ROOT}/data/walk_path.json", "w")); print("length m", round(u[-1]), "on road m", round(onr.sum()*.5), "closest wall m", round(float(f(sm).min()), 2)); json.dump(sm.tolist(), open(f"{CACHE}/walk.json", "w"))
