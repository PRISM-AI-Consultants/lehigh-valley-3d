"""Hero manifest: rectangle, meshes present, and which generic buildings the detailed ones replace (index within each tile)."""
import json, importlib; from hero_lib import *; C = importlib.import_module("30_check_tiles")
K = set(json.load(open(f"{CACHE}/hero_ids.json"))); rep = {}
for t in ("L1_456_4492", "L1_460_4492"):
    m, a = C.unpack(f"{TILES}/B_{t}.js"); rep[t] = [i for i, v in enumerate(m["ids"]) if v in K]
json.dump(dict(rect=[X0, -Y1, X1, -Y0], meshes=[n for n in ("H_ground", "H_buildings", "H_street") if os.path.exists(f"{TILES}/{n}.js")], replaces=rep), open(f"{TILES}/hero.json", "w")); print({k: len(v) for k, v in rep.items()}, "of", len(K))
