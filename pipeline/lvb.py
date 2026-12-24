"""LVB: tiny offline tile container = JSON header + raw typed arrays, gzipped, wrapped as a .js file so the viewer works from file://."""
import json, gzip, base64, numpy as np, os
T = {"int16": "i2", "uint16": "u2", "uint8": "u1", "int8": "i1", "float32": "f4", "uint32": "u4"}
def pack(name, meta, arrays, path, blobs=None):
    h = {"meta": meta, "a": {}, "b": {}}; parts = []; off = 0
    def add(b):
        nonlocal off
        o = off; parts.append(b); pad = (-len(b)) % 4; parts.append(b"\0"*pad); off += len(b)+pad; return o
    for k, v in arrays.items():
        v = np.ascontiguousarray(v); h["a"][k] = [T[v.dtype.name], add(v.tobytes()), int(v.size)]
    for k, v in (blobs or {}).items(): h["b"][k] = [add(v), len(v)]
    hb = json.dumps(h, separators=(",", ":")).encode(); hb += b" "*((-len(hb)) % 4)
    raw = len(hb).to_bytes(4, "little")+hb+b"".join(parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f: f.write(f'LVB("{name}","{base64.b64encode(gzip.compress(raw, 6)).decode()}")')
    return os.path.getsize(path)
