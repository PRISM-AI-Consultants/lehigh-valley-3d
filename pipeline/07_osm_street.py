"""All mapped OSM street detail inside the hero zone, every tag kept (trees, lamps, signals, crossings, sidewalks, materials)."""
import osmium, json, shapely, geopandas as gpd, pandas as pd
from pyproj import Transformer
from lvconfig import *
inv = Transformer.from_crs(CRS, 4326, always_xy=True); x0, y0, x1, y1 = HERO
W, S = inv.transform(x0, y0); E, N = inv.transform(x1, y1); W -= .002; S -= .002; E += .002; N += .002
f = osmium.geom.WKBFactory(); R = []
fp = osmium.FileProcessor(f"{CACHE}/pa.osm.pbf").with_locations().with_areas().with_filter(osmium.filter.EmptyTagFilter())
for o in fp:
    try:
        if o.is_node(): 
            p = o.location
            if W < p.lon < E and S < p.lat < N: R.append(("n", o.id, dict(o.tags), shapely.Point(p.lon, p.lat)))
        elif o.is_way():
            n = o.nodes[0]
            if W-.01 < n.lon < E+.01 and S-.01 < n.lat < N+.01 and not o.is_closed(): R.append(("w", o.id, dict(o.tags), shapely.from_wkb(f.create_linestring(o))))
        elif o.is_area():
            n = next(iter(o.outer_rings()))[0]
            if W-.01 < n.lon < E+.01 and S-.01 < n.lat < N+.01: R.append(("a", o.orig_id(), dict(o.tags), shapely.from_wkb(f.create_multipolygon(o))))
    except Exception: pass
g = gpd.GeoDataFrame({"t": [r[0] for r in R], "id": [r[1] for r in R], "tags": [json.dumps(r[2]) for r in R]}, geometry=[r[3] for r in R], crs=4326).to_crs(CRS)
g.to_parquet(f"{CACHE}/osm_street.parquet"); print(len(g))
