"""Woodland cover from 2019 USGS lidar: share of returns 5 to 40 m above ground per 40 m cell, buildings removed. Used only to even out leaf colour between the April and July 2022 flights.
-> .cache/canopy.npy (float 0..1, NaN where no lidar), row 0 = north"""
import glob, os, time, numpy as np, geopandas as gpd, concurrent.futures as cf; from rasterio.features import rasterize; from rasterio.transform import from_origin
from lvconfig import *; import terrain as TR
DT = np.dtype([("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("c", "u1"), ("r", "u1")]); R = 40
def one(f):
    _, x, y = os.path.basename(f)[:-4].split("_"); x, y = int(x)*1000, int(y)*1000; a = np.fromfile(f, DT); k = max(1, len(a)//500000); a = a[::k]; X, Y = a["x"].astype("f8")+x, a["y"].astype("f8")+y; h = a["z"]-TR.z10(X, Y); j = np.clip((a["x"]/R).astype(int), 0, 99); i = np.clip(((4000-a["y"])/R).astype(int), 0, 99)
    n = np.zeros((100, 100)); t = np.zeros((100, 100)); np.add.at(n, (i, j), 1); np.add.at(t, (i, j), (h > 5) & (h < 40) & (a["c"] == 1)); return x, y, np.where(n > 5, t/np.maximum(n, 1), np.nan)
if __name__ == "__main__":
    t = time.time(); G = np.full(((YMAX-YMIN)//R, (XMAX-XMIN)//R), np.nan, "f4")
    with cf.ProcessPoolExecutor(4) as ex:
        for x, y, a in ex.map(one, glob.glob(f"{CACHE}/pts/L1_*.bin"), chunksize=4): r, c = (YMAX-y-4000)//R, (x-XMIN)//R; G[r:r+100, c:c+100] = a
    b = gpd.read_parquet(f"{CACHE}/buildings_all.parquet", columns=["geometry"]); m = rasterize([(g, 1) for g in b.geometry], (G.shape[0]*4, G.shape[1]*4), transform=from_origin(XMIN, YMAX, 10, 10), dtype="u1").reshape(G.shape[0], 4, G.shape[1], 4).mean((1, 3)); G = np.where(np.isnan(G), G, np.clip(G-m, 0, 1)); np.save(f"{CACHE}/canopy.npy", G); print("cells", np.isfinite(G).sum(), "wooded share", round(float(np.nanmean(G > .35)), 3), round(time.time()-t), "s")
