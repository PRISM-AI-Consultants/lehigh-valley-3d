"""Downtown 0.5 m rasters from the four 2024 lidar tiles: top of building-class returns, bare ground, all in EPSG:26918 / NAVD88 m. -> .cache/d24_{top,gnd}.npy + .json"""
import laspy, numpy as np, glob, json, concurrent.futures as cf, time
from pyproj import Transformer
from lvconfig import *
RES = .5; F = sorted(glob.glob(f"{CACHE}/d24/*.laz"))
def rd(f):
    l = laspy.read(f); c = np.asarray(l.classification); rn = np.asarray(l.return_number); m = (c == 1) | (c == 2) | (c == 6)      # crowns of tall towers are left unclassified (1) by the survey
    E, N = Transformer.from_crs("EPSG:2272", CRS, always_xy=True).transform(np.asarray(l.x)[m], np.asarray(l.y)[m]); z = np.asarray(l.z)[m]*1200/3937
    return E.astype("f8"), N, z.astype("f4"), c[m]
if __name__ == "__main__":
    t = time.time()
    with cf.ProcessPoolExecutor(3) as ex: R = list(ex.map(rd, F))
    for f, r in zip(F, R): print(os.path.basename(f)[-12:-4], [round(v) for v in (r[0].min()-E0, r[0].max()-E0, r[1].min()-N0, r[1].max()-N0)], len(r[0]))
    E, N, z, c = [np.concatenate(v) for v in zip(*R)]; x0, y1 = np.floor(E.min()), np.ceil(N.max()); W, H = int((E.max()-x0)/RES)+1, int((y1-N.min())/RES)+1
    k = ((y1-N)/RES).astype("i8")*W+((E-x0)/RES).astype("i8")
    top = np.full(W*H, -1e9, "f4"); m = c != 2; np.maximum.at(top, k[m], z[m]); top[top < -1e8] = np.nan
    m = c == 2; s = np.bincount(k[m], z[m], W*H); n = np.bincount(k[m], minlength=W*H); g = np.where(n > 0, s/np.maximum(n, 1), np.nan).astype("f4")
    np.save(f"{CACHE}/d24_top.npy", top.reshape(H, W)); np.save(f"{CACHE}/d24_gnd.npy", g.reshape(H, W)); json.dump(dict(x0=x0, y1=y1, res=RES, W=W, H=H), open(f"{CACHE}/d24.json", "w")); print(W, H, round(time.time()-t), "s")
