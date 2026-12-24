"""USGS 3DEP 1/3 arc-second DEM -> 10 m UTM grid over the whole block (windowed read of one public COG)."""
import rasterio, numpy as np, time
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from lvconfig import *
SRC = "/vsicurl/https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current/n41w076/USGS_13_n41w076.tif"
P = 200
w, h = (XMAX-XMIN+2*P)//10, (YMAX-YMIN+2*P)//10
dst = np.full((h, w), np.nan, "float32"); T = from_origin(XMIN-P, YMAX+P, 10, 10)
t = time.time()
with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES", VSI_CACHE=True, GDAL_CACHEMAX=1024):
    with rasterio.open(SRC) as s:
        print(s.crs, s.res, s.bounds, s.nodata, s.tags())
        reproject(rasterio.band(s, 1), dst, dst_transform=T, dst_crs=CRS, dst_nodata=np.nan, resampling=Resampling.bilinear, num_threads=4)
with rasterio.open(f"{DATA}/dem_10m_utm18n_navd88.tif", "w", driver="GTiff", width=w, height=h, count=1, dtype="float32",
                   crs=CRS, transform=T, nodata=np.nan, compress="deflate", predictor=3, tiled=True) as o: o.write(dst, 1)
print("nan", np.isnan(dst).sum(), "min/max", np.nanmin(dst), np.nanmax(dst), round(time.time()-t), "s")
