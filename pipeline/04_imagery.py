"""USDA NAIP orthophotos (public domain) per tile from the USGS National Map image service. Resumable."""
import os, sys, requests, concurrent.futures as cf, time, geopandas as gpd
from shapely.geometry import box
from lvconfig import *
S = "https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer/exportImage"
out = f"{CACHE}/img"; os.makedirs(out, exist_ok=True)
cty = gpd.read_file(f"{CACHE}/counties.geojson").to_crs(CRS).union_all()
jobs = [(0, x, y, 1024) for x, y in tiles(0)] + [(2, x, y, 2048) for x, y in tiles(2)] + \
       [(1, x, y, 2048) for x, y in tiles(1) if box(x, y, x+4000, y+4000).intersects(cty)]
def get(j):
    l, x, y, px = j; s = SIZES[l]; f = f"{out}/{tid(l,x,y)}.jpg"
    if os.path.exists(f) and os.path.getsize(f) > 5000: return 0
    for a in range(5):
        try:
            r = requests.get(S, params=dict(bbox=f"{x},{y},{x+s},{y+s}", bboxSR=26918, imageSR=26918, size=f"{px},{px}", format="jpg", compressionQuality=88, interpolation="RSP_BilinearInterpolation", f="image"), headers=UA, timeout=90)
            if r.ok and r.content[:2] == b"\xff\xd8": open(f, "wb").write(r.content); return 0
            err = r.status_code
        except Exception as e: err = type(e).__name__
        time.sleep(3*(a+1))
    print("FAIL", tid(l, x, y), err, flush=True); return 1
print(len(jobs), "images", flush=True); t = time.time(); bad = 0
with cf.ThreadPoolExecutor(8) as ex:
    for i, b in enumerate(ex.map(get, jobs)):
        bad += b
        if i % 20 == 0: print(i, bad, round(time.time()-t), "s", flush=True)
print("done", bad, "failed", round(time.time()-t), "s")
