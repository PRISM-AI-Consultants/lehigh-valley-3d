"""List what is on disk for the viewer, plus the two-county mask. -> viewer/tiles/manifest.js"""
import glob, re, json, io, base64, numpy as np, geopandas as gpd
from PIL import Image; from rasterio.features import rasterize; from rasterio.transform import from_origin; from scipy.ndimage import gaussian_filter
from lvconfig import *
c = gpd.read_file(f"{CACHE}/counties.geojson").to_crs(CRS); W, H = 1440, 1280
m = rasterize([(g, 255) for g in c.geometry], (H, W), transform=from_origin(XMIN, YMAX, 50, 50), dtype="uint8"); b = io.BytesIO(); Image.fromarray(gaussian_filter(m.astype("f4"), 1.2).astype("u1")).save(b, "PNG")
f = [os.path.basename(p)[:-3] for p in glob.glob(f"{TILES}/*.js")]; L = {l: sorted(x[2:] for x in f if x.startswith(f"T_L{l}")) for l in (0, 1, 2)}
h = f"{TILES}/hero.json"; hero = json.load(open(h)) if os.path.exists(h) else None
def season():
    """Leaf-off correction, display only. Image = woodland share from lidar. leaf = average colour of green woodland per unit brightness of brown woodland, both read from the NAIP image itself, linear light."""
    c = np.load(f"{CACHE}/canopy.npy"); R = 40; A = np.zeros((*c.shape, 3), "f4")
    for l, s in ((0, 8000), (1, 4000)):
        for f in glob.glob(f"{CACHE}/img/L{l}_*.jpg"):
            _, x, y = os.path.basename(f)[:-4].split("_"); x, y = int(x)*1000, int(y)*1000; k = s//R; a = np.asarray(Image.open(f).convert("RGB").resize((k, k), Image.BOX), "f4")/255; i, j = (YMAX-y-s)//R, (x-XMIN)//R; A[i:i+k, j:j+k] = np.where(a <= .04045, a/12.92, ((a+.055)/1.055)**2.4)
    w = np.nan_to_num(c) > .6; d = A[..., 0]/np.maximum(A[..., 1], 1e-4); br, gr = w & (d > 1.1), w & (d < .85); mb, mg = np.median(A[br], 0), np.median(A[gr], 0); leaf = mg/(mb@np.array([.3, .59, .11])); print("woodland cells brown", int(br.sum()), mb.round(3), "green", int(gr.sum()), mg.round(3), "leaf", leaf.round(3))
    b = io.BytesIO(); Image.fromarray((gaussian_filter(np.nan_to_num(c), .7)*255).astype("u1")).save(b, "PNG"); return json.dumps(dict(leaf=[round(float(v), 4) for v in leaf], img="data:image/png;base64,"+base64.b64encode(b.getvalue()).decode()))
S = lambda v: "new Set("+json.dumps(v)+")"
open(f"{TILES}/manifest.js", "w").write("window.LV_MANIFEST={L0:"+json.dumps([[int(v)*1000 for v in x.split("_")[1:]] for x in L[0]])+",L1:"+S(L[1])+",L2:"+S(L[2])+",B:"+S(sorted(x[2:] for x in f if x.startswith("B_")))+",hero:"+json.dumps(hero)+',bridges:'+str(int(os.path.exists(f"{TILES}/BR.js")))+',trees:'+json.dumps([k for k in ("TR", "TR_beth", "TR_easton") if os.path.exists(f"{TILES}/{k}.js")])+',season:'+season()+',walk:'+(open(f"{ROOT}/data/walk_path.json").read() if os.path.exists(f"{ROOT}/data/walk_path.json") else 'null')+',county:"data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()+'"};')
print({k: len(v) for k, v in L.items()}, "buildings", sum(x.startswith("B_") for x in f), "hero", bool(hero))
