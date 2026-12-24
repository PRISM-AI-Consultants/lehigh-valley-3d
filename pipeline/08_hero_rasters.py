"""Pilot-area rasters straight from the 2024 lidar: ground, top surface, intensity, density at 0.25 m. EPSG:26918, NAVD88 m."""
import laspy, numpy as np, sys, glob, rasterio, time
from pyproj import Transformer
from rasterio.transform import from_origin
from lvconfig import *
x0, y0, x1, y1 = [float(v) for v in sys.argv[1:5]]; tag = sys.argv[5]; names = sys.argv[6:]; RES = .25; t0 = time.time()
P = []
for n in names:
    f = glob.glob(f"{CACHE}/d24/*_{n}CA.laz")[0]
    with laspy.open(f) as r:
        crs = r.header.parse_crs(); print(n, crs.name if crs else None, r.header.point_count, r.header.creation_date, r.header.point_format.id)
        t = Transformer.from_crs("EPSG:2272", CRS, always_xy=True); it = Transformer.from_crs(CRS, "EPSG:2272", always_xy=True)
        c = np.array([it.transform(a, b) for a in (x0-5, x1+5) for b in (y0-5, y1+5)]); bx = [*c.min(0), *c.max(0)]
        for l in r.chunk_iterator(4_000_000):
            X, Y = np.asarray(l.x), np.asarray(l.y); m = (X > bx[0]) & (X < bx[2]) & (Y > bx[1]) & (Y < bx[3])
            if not m.any(): continue
            E, N = t.transform(X[m], Y[m]); P.append(np.column_stack([E, N, np.asarray(l.z)[m]*1200/3937, np.asarray(l.classification)[m], np.asarray(l.return_number)[m], np.asarray(l.number_of_returns)[m], np.asarray(l.intensity)[m]]))
P = np.concatenate(P); m = (P[:, 0] >= x0) & (P[:, 0] < x1) & (P[:, 1] >= y0) & (P[:, 1] < y1); P = P[m]
print("points", len(P), "density/m2", round(len(P)/((x1-x0)*(y1-y0)), 1), "classes", dict(zip(*np.unique(P[:, 3], return_counts=True))), round(time.time()-t0), "s")
np.save(f"{CACHE}/hero_{tag}.npy", P.astype("f8"))
