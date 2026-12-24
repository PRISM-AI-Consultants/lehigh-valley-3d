"""1 m lidar DEM for the core cities, windowed straight out of the public USGS cloud GeoTIFFs. -> .cache/dem1m_abe.tif, .cache/dem1m_easton.tif
Newest first: 2024 Allentown orthoimagery lidar (D24), then 2019 Northcentral B19 where D24 has no cell."""
import os, sys, requests, re, numpy as np, rasterio, concurrent.futures as cf, time
from rasterio.windows import from_bounds; from rasterio.transform import from_origin; from rasterio.warp import reproject, Resampling
from lvconfig import *
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_HTTP_USERAGENT="geodata-build/1.0", GDAL_HTTP_MAX_RETRY="4", GDAL_CACHEMAX="256")
S3 = "https://prd-tnm.s3.amazonaws.com"; RES = 2.0   # stored at 2 m: the finest terrain grid drawn from it is 5 m
def keys(proj):
    r = requests.get(S3, params={"prefix": f"StagedProducts/Elevation/1m/Projects/{proj}/TIFF/", "max-keys": 1000}, headers=UA, timeout=60).text
    return re.findall(r"<Key>([^<]+\.tif)</Key>", r)
def read(j):
    k, (x0, y0, x1, y1) = j; m = re.search(r"x(\d+)y(\d+)", k); cx, cy = int(m[1])*1e4, int(m[2])*1e4
    a, b, c, d = max(x0, cx), max(y0, cy-1e4), min(x1, cx+1e4), min(y1, cy)
    if a >= c or b >= d: return None
    with rasterio.open(f"/vsicurl/{S3}/{k}") as s:
        w = from_bounds(a, b, c, d, s.transform); v = s.read(1, window=w, out_shape=(int((d-b)/RES), int((c-a)/RES)), resampling=Resampling.average, boundless=True, fill_value=s.nodata, masked=True)
        return k, s.crs.to_epsg(), a, d, v.filled(np.nan).astype("f4")
A = [(k, 0) for k in keys("PA_AllentownOrthoLidar_D24")]; B = [(k, 1) for k in keys("PA_Northcentral_2019_B19")]
print(len(A), "D24 tiles,", len(B), "B19 tiles", flush=True)
for nm, bb in (("abe", (455900, 4491900, 472100, 4500100)), ("easton", (479900, 4499900, 484100, 4508100))):
    t = time.time(); W, H = int((bb[2]-bb[0])/RES), int((bb[3]-bb[1])/RES); out = np.full((H, W), np.nan, "f4"); src = np.zeros((H, W), "u1")
    with cf.ThreadPoolExecutor(8) as ex: R = list(ex.map(lambda q: (q[1], read((q[0], bb))), A+B))
    for pri, r in sorted([r for r in R if r[1]], key=lambda r: r[0]):
        k, ep, a, d, v = r; j, i = int(round((a-bb[0])/RES)), int(round((bb[3]-d)/RES)); o = out[i:i+v.shape[0], j:j+v.shape[1]]; v = v[:o.shape[0], :o.shape[1]]; m = np.isnan(o) & np.isfinite(v) & (v > -50); o[m] = v[m]; src[i:i+v.shape[0], j:j+v.shape[1]][m] = pri+1
        print("  ", k.split("/")[-1], ep, int(m.sum()))
    with rasterio.open(f"{CACHE}/dem1m_{nm}.tif", "w", driver="GTiff", height=H, width=W, count=1, dtype="float32", crs=CRS, transform=from_origin(bb[0], bb[3], RES, RES), compress="deflate", tiled=True, nodata=np.nan) as s: s.write(out, 1)
    print(nm, "nan%", round(float(np.isnan(out).mean()*100), 2), "D24%", round(float((src == 1).mean()*100), 1), "B19%", round(float((src == 2).mean()*100), 1), round(time.time()-t), "s", flush=True)
