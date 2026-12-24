"""Minimal glTF 2.0 binary writer. Metres, Y up, -Z north. Every file carries its CRS and origin in asset.extras."""
import json, struct, numpy as np
from lvconfig import CRS, E0, N0
CT = {"f4": 5126, "u4": 5125, "u2": 5123, "u1": 5121, "i1": 5120}; TY = {1: "SCALAR", 2: "VEC2", 3: "VEC3", 4: "VEC4"}
class GLB:
    def __init__(s, title, notes="", attribution="", georef=True):
        x = dict(title=title, notes=notes, attribution=attribution, units="metre")
        if georef: x |= dict(crs=CRS, vertical="NAVD88 metres", origin_easting=E0, origin_northing=N0, axes="X = easting - origin, Y = height, Z = -(northing - origin)")
        s.j = dict(asset=dict(version="2.0", generator="lehigh-valley-3d", extras=x), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[]); s.b = []; s.n = 0
    def view(s, raw, target=None, stride=None):
        v = dict(buffer=0, byteOffset=s.n, byteLength=len(raw)); s.b.append(raw); pad = -len(raw) % 4; s.b.append(b"\0"*pad); s.n += len(raw)+pad
        if target: v["target"] = target
        if stride: v["byteStride"] = stride
        s.j["bufferViews"].append(v); return len(s.j["bufferViews"])-1
    def acc(s, a, norm=False, index=False, mm=False):
        a = np.ascontiguousarray(a); k = 1 if a.ndim == 1 else a.shape[1]; w = a.itemsize*k; raw = a; st = None
        if not index and w % 4:                       # vertex attributes must sit on 4 byte strides
            st = w+(-w % 4); p = np.zeros((len(a), st//a.itemsize), a.dtype); p[:, :k] = a.reshape(len(a), k); raw = p
        d = dict(bufferView=s.view(raw.tobytes(), 34963 if index else 34962, st), componentType=CT[a.dtype.str[1:]], count=len(a), type=TY[k])
        if norm: d["normalized"] = True
        if mm: d["min"] = [float(v) for v in a.min(0)]; d["max"] = [float(v) for v in a.max(0)]
        s.j["accessors"].append(d); return len(s.j["accessors"])-1
    def mat(s, name, color=(1, 1, 1, 1), rough=.85, metal=0., tex=None, double=False, emissive=None):
        for i, m in enumerate(s.j["materials"]):
            if m["name"] == name: return i
        p = dict(baseColorFactor=list(color), roughnessFactor=rough, metallicFactor=metal)
        if tex is not None:
            s.j.setdefault("images", []).append(dict(mimeType="image/jpeg", bufferView=s.view(tex))); s.j.setdefault("samplers", [dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)]); s.j.setdefault("textures", []).append(dict(source=len(s.j["images"])-1, sampler=0)); p["baseColorTexture"] = dict(index=len(s.j["textures"])-1)
        m = dict(name=name, pbrMetallicRoughness=p)
        if double: m["doubleSided"] = True
        if emissive: m["emissiveFactor"] = list(emissive)
        s.j["materials"].append(m); return len(s.j["materials"])-1
    def prim(s, pos, idx, mat, normal=None, uv=None, color=None, extra=None):
        a = dict(POSITION=s.acc(pos.astype("f4"), mm=True))
        if normal is not None: a["NORMAL"] = s.acc(normal.astype("f4"))
        if uv is not None: a["TEXCOORD_0"] = s.acc(uv.astype("f4"))
        if color is not None: a["COLOR_0"] = s.acc(color, norm=True)
        for k, v in (extra or {}).items(): a[k] = s.acc(v)
        t = "u2" if len(pos) < 65535 else "u4"; return dict(attributes=a, indices=s.acc(idx.astype(t), index=True), material=mat)
    def mesh(s, name, prims): s.j["meshes"].append(dict(name=name, primitives=prims)); return len(s.j["meshes"])-1
    def node(s, name, mesh=None, parent=None, extras=None, **kw):
        d = dict(name=name, **kw)
        if mesh is not None: d["mesh"] = mesh
        if extras: d["extras"] = extras
        s.j["nodes"].append(d); i = len(s.j["nodes"])-1
        (s.j["scenes"][0]["nodes"] if parent is None else s.j["nodes"][parent].setdefault("children", [])).append(i); return i
    def save(s, path):
        s.j["buffers"] = [dict(byteLength=s.n)]; h = json.dumps(s.j, separators=(",", ":")).encode(); h += b" "*(-len(h) % 4); n = 12+8+len(h)+8+s.n
        with open(path, "wb") as f: f.write(struct.pack("<4sIIII", b"glTF", 2, n, len(h), 0x4E4F534A)); f.write(h); f.write(struct.pack("<II", s.n, 0x004E4942)); [f.write(x if isinstance(x, bytes) else bytes(x)) for x in s.b]
        return n
def lin16(rgb):
    """8 bit sRGB colour to the linear 16 bit vertex colour glTF expects."""
    c = np.clip(np.asarray(rgb, "f4")/255, 0, 1)**2.2; return np.c_[np.round(c*65535), np.full(len(c), 65535.)].astype("u2")
