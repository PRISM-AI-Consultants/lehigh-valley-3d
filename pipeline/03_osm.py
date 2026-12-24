"""Clip the Geofabrik Pennsylvania extract (ODbL, (c) OpenStreetMap contributors) to layers in EPSG:26918.
Writes data/osm.gpkg: roads, rail, water, waterways, buildings, landuse, places, pois."""
import osmium, osmium.filter as of, shapely, geopandas as gpd, time, sys, numpy as np
from pyproj import Transformer
from lvconfig import *
W, S, E, N = -75.98, 40.38, -74.97, 41.0
t0 = time.time()
KEYS = ("highway", "railway", "waterway", "natural", "water", "building", "building:part", "landuse", "leisure", "place", "bridge", "man_made", "amenity", "aeroway", "historic", "tourism")
KEEP = ("name", "ref", "highway", "railway", "waterway", "natural", "water", "building", "building:part", "landuse", "leisure", "place", "bridge", "bridge:structure", "bridge:name", "man_made",
        "amenity", "aeroway", "historic", "tourism", "tunnel", "layer", "lanes", "width", "oneway", "height", "min_height", "building:levels", "roof:shape", "service", "surface", "population", "covered", "location", "intermittent", "start_date")
wkb = osmium.geom.WKBFactory(); L = {k: [] for k in ("lines", "areas", "points")}
fp = osmium.FileProcessor(f"{CACHE}/pa.osm.pbf", osmium.osm.NODE | osmium.osm.WAY | osmium.osm.RELATION | osmium.osm.AREA) \
    .with_locations().with_areas(of.KeyFilter("building", "building:part", "natural", "water", "waterway", "landuse", "leisure", "man_made", "aeroway", "amenity")).with_filter(of.EmptyTagFilter()).with_filter(of.KeyFilter(*KEYS))
def tg(o): return {k: v for k in KEEP if (v := o.tags.get(k))}
for o in fp:
    try:
        if o.is_node():
            lo, la = o.location.lon, o.location.lat
            if W < lo < E and S < la < N and ("place" in o.tags or (("tourism" in o.tags or "historic" in o.tags or "amenity" in o.tags) and "name" in o.tags)):
                L["points"].append((o.id, tg(o), shapely.Point(lo, la)))
        elif o.is_way():
            if not any(k in o.tags for k in ("highway", "railway", "waterway", "aeroway")): continue
            n = o.nodes[0]
            if not (W-.1 < n.lon < E+.1 and S-.1 < n.lat < N+.1): continue
            L["lines"].append((o.id, tg(o), shapely.from_wkb(wkb.create_linestring(o))))
        elif o.is_area():
            r = next(iter(o.outer_rings())); n = r[0]
            if not (W-.2 < n.lon < E+.2 and S-.2 < n.lat < N+.2): continue
            L["areas"].append((("w" if o.from_way() else "r")+str(o.orig_id()), tg(o), shapely.from_wkb(wkb.create_multipolygon(o))))
    except Exception as ex: pass
print({k: len(v) for k, v in L.items()}, round(time.time()-t0), "s", flush=True)
def gdf(rows):
    import pandas as pd
    d = pd.DataFrame([r[1] for r in rows]); d.insert(0, "osm_id", [str(r[0]) for r in rows])
    return gpd.GeoDataFrame(d, geometry=[r[2] for r in rows], crs=4326).to_crs(CRS).cx[XMIN:XMAX, YMIN:YMAX].reset_index(drop=True)
G = {k: gdf(v) for k, v in L.items()}
for k, g in G.items(): g.to_parquet(f"{CACHE}/osm_{k}.parquet"); print(k, len(g))
print(round(time.time()-t0), "s")
