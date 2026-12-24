"""Overture Maps building footprints for the block (ODbL; carries OSM, Microsoft, Google, Esri sources per feature)."""
import duckdb, time
from lvconfig import *
REL = "2026-12-16.0"; t = time.time()
c = duckdb.connect(); c.execute("INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial; SET s3_region='us-west-2'; SET threads=16;")
c.execute(f"""COPY (SELECT id, sources[1].dataset AS src, sources[1].record_id AS rec, height, num_floors, min_height, subtype, class, names.primary AS name, roof_shape, has_parts, ST_AsWKB(geometry) AS wkb
 FROM read_parquet('s3://overturemaps-us-west-2/release/{REL}/theme=buildings/type=building/*', hive_partitioning=1)
 WHERE bbox.xmin > -75.93 AND bbox.xmax < -75.0 AND bbox.ymin > 40.38 AND bbox.ymax < 41.0) TO '{CACHE}/overture_bld.parquet' (FORMAT PARQUET)""")
print(c.execute(f"SELECT src, count(*), count(height), count(num_floors) FROM '{CACHE}/overture_bld.parquet' GROUP BY 1 ORDER BY 2 DESC").fetchall(), round(time.time()-t), "s")
