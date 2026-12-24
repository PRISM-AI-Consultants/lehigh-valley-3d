"""Shared geometry contract for the Lehigh Valley 3D master. Every script imports this.

Master CRS : EPSG:26918 (NAD83 / UTM zone 18N), metres. Heights: NAVD88 metres, no vertical exaggeration.
Scene axes : X = E - E0, Y = height (NAVD88), Z = -(N - N0)   (glTF, right handed, Y up, 1 unit = 1 m)
"""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, ".cache")
DATA = os.path.join(ROOT, "data")
TILES = os.path.join(ROOT, "viewer", "tiles")
CRS = "EPSG:26918"
E0, N0 = 460000.0, 4496000.0          # scene origin, on the tile grid, 1.4 km N of Center Square
XMIN, YMIN, XMAX, YMAX = 424000, 4472000, 496000, 4536000   # covers both counties
SIZES = {0: 8000, 1: 4000, 2: 2000}   # quadtree tile size by level, metres
GSTEP = {0: 50, 1: 20, 2: 5}         # terrain grid spacing by level, metres
# level-1 cells (SW corner) refined to level 2: Allentown, Bethlehem, Easton
CORE = [(x, y) for x in (456000, 460000, 464000, 468000) for y in (4492000, 4496000)] + \
       [(480000, 4500000), (480000, 4504000)]
# downtown Allentown hero zone: dense 2024 lidar, measured roof forms, trees
HERO = (458600, 4493200, 461400, 4496000)
UA = {"User-Agent": "geodata-build/1.0"}

def tid(l, x, y): return f"L{l}_{int(x)//1000}_{int(y)//1000}"
def tiles(level):
    s = SIZES[level]
    if level < 2:
        return [(x, y) for x in range(XMIN, XMAX, s) for y in range(YMIN, YMAX, s)]
    return [(cx + i * s, cy + j * s) for cx, cy in CORE for i in (0, 1) for j in (0, 1)]
