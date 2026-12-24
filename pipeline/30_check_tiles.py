"""Decode every shipped building tile exactly as the viewer does and test it. Exits 1 on any failure."""
import glob, gzip, base64, json, numpy as np, sys, collections
from lvconfig import *
TY = {"i1": "i1", "i2": "<i2", "u2": "<u2", "u1": "u1", "f4": "<f4", "u4": "<u4"}
def unpack(f):
    s = open(f).read(); raw = gzip.decompress(base64.b64decode(s[s.index('","')+3:-2])); n = int.from_bytes(raw[:4], "little"); h = json.loads(raw[4:4+n]); o = 4+n
    return h["meta"], {k: np.frombuffer(raw, TY[t], c, o+p) for k, (t, p, c) in h["a"].items()}
if __name__ == "__main__":
    bad = 0; ids = collections.Counter(); ntri = nb = 0; worst = (0, ""); ext = (0, "")
    for f in sorted(glob.glob(f"{TILES}/B_*.js")):
        m, a = unpack(f); p = a["p"].reshape(-1, 4)[:, :3]/np.array([8, 32, 8]); t = a["i"].reshape(-1, 3); e = max(np.linalg.norm(p[t[:, i]][:, [0, 2]]-p[t[:, (i+1) % 3]][:, [0, 2]], axis=1).max() for i in range(3)); nm = os.path.basename(f)[2:-3]
        worst = max(worst, (float(e), nm)); ext = max(ext, (float(np.abs(p[:, [0, 2]]).max()), nm)); ids.update(m["ids"]); ntri += len(t); nb += m["n"]
        if e > 1500 or len(m["ids"]) != len(a["t0"]) or t.max() >= len(p): bad += 1; print("BAD", nm, e)
    dup = [k for k, v in ids.items() if v > 1]
    print(json.dumps(dict(buildings=nb, triangles=ntri, longest_edge_m=worst, max_offset_from_tile_centre_m=ext, duplicate_ids=len(dup), bad_tiles=bad))); sys.exit(bool(bad or dup))
