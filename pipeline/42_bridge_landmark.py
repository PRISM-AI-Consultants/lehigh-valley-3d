"""Landmark record for the Eighth Street Bridge, with deck and bank checked separately. -> landmarks/eighth-street-bridge/, docs/eighth_bridge_check.json
Deck height is also compared with the 2019 regional lidar, which was not used to build it."""
import json, os, importlib, numpy as np; from pyproj import Transformer
from lvconfig import *; from glb import GLB, lin16; import terrain as TR; B = importlib.import_module("15_eighth_bridge")
DT = np.dtype([("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("c", "u1"), ("r", "u1")]); m, u, n, F, D, org = B.m, B.u, B.n, B.F, B.D, B.org; rnd = lambda v: round(float(v), 2)
def so(E, N): q = np.c_[E, N]-m; x = q@u; return x-org, q@n-np.polyval(F, x)
P = []
for x, y in ((460000, 4492000), (456000, 4492000)): a = np.fromfile(f"{CACHE}/pts/{tid(1, x, y)}.bin", DT); P.append(np.c_[a["x"].astype("f8")+x, a["y"].astype("f8")+y, a["z"], a["c"]])
P = np.concatenate(P); P = P[(P[:, 0] > 460000) & (P[:, 0] < 460300) & (P[:, 1] > 4493700) & (P[:, 1] < 4494400)]; s, o = so(P[:, 0], P[:, 1]); h = P[:, 2]-np.polyval(D, s+org)
k = (s > 15) & (s < 585) & (abs(o) < 4.5) & (abs(h) < 3) & (P[:, 3] != 2); d19 = h[k]; k2 = k & (s > 545); late = h[k2]
s4, o4, h4, c4 = B.M["x"]-org, B.M["o"], B.M["h"], B.M["c"]; cen = []
for lo, hi in ((50, 200), (200, 350), (350, 535)):
    q = (s4 > lo) & (s4 < hi) & (h4 > 2) & (h4 < 2.7); w, e = o4[q & (o4 < -5) & (o4 > -9)], o4[q & (o4 > 5) & (o4 < 9)]; cen.append(rnd(abs((np.median(w)+np.median(e))/2)))
lamp = []
for st in B.main: q = (abs(s4-(st-org)) < 4) & (h4 > 4.2) & (h4 < 6.5) & (abs(abs(o4)-B.HW) < .8); lamp.append(rnd(abs(np.median(s4[q])-(st-org))) if q.sum() > 5 else None)
bank = {}
for nm, (lo, hi) in dict(north=(55, 100), valley=(200, 330), south=(455, 520)).items():
    E, N, z, c = L24 if "L24" in globals() else globals().setdefault("L24", B.lidar()); a, b = so(E, N); q = (c == 2) & (a > lo) & (a < hi) & (abs(b) > 9) & (abs(b) < 15.9); e = TR.zbest(E[q], N[q])-z[q]; bank[nm] = dict(returns=int(q.sum()), median_m=rnd(np.median(e)), p90_abs_m=rnd(np.percentile(abs(e), 90)))
chk = dict(deck_vs_2024_fit_rmse_m=B.J["deck_fit_rmse_m"], deck_vs_2019_independent=dict(returns=int(k.sum()), median_m=rnd(np.median(d19)), p90_abs_m=rnd(np.percentile(abs(d19), 90))), deck_past_2024_survey_vs_2019=dict(returns=int(k2.sum()), median_m=rnd(np.median(late)) if k2.sum() else None), centreline_offset_m=dict(north=cen[0], middle=cen[1], south=cen[2]), lamp_station_offset_m=lamp, ground_model_vs_2024_ground=bank, south_pier_check=B.J["below_deck_returns"])
json.dump(chk, open(f"{ROOT}/docs/eighth_bridge_check.json", "w"), indent=1); print(json.dumps(chk))
z = np.load(f"{CACHE}/eighth_bridge.npz"); p, c, i = z["p"].reshape(-1, 3).astype("f8"), z["c"].reshape(-1, 4), z["i"].reshape(-1, 3); mid = B.main[4]; pt = m+u*mid+n*np.polyval(F, mid); g0 = B.gnd(mid); O = np.array([pt[0]-E0, g0, N0-pt[1]]); lid = "eighth-street-bridge"; d = f"{ROOT}/landmarks/{lid}"; os.makedirs(d, exist_ok=True)
g = GLB("Eighth Street Bridge", "Metres, origin on the ground at the anchor, +X east, +Y up, -Z north. _EVIDENCE 6 measured, 7 photo guided, 5 inferred.", "OpenStreetMap contributors, ODbL; U.S. Geological Survey", georef=False); M = g.mat("Concrete", rough=.88)
g.node(lid, g.mesh(lid, [g.prim((p-O).astype("f4"), i.ravel(), M, None, None, lin16(c[:, :3]), dict(_EVIDENCE=c[:, 3]))]), extras=dict(id=lid, osm_way=B.ID)); size = g.save(f"{d}/model.glb"); lo, la = Transformer.from_crs(CRS, "EPSG:4326", always_xy=True).transform(*pt)
src = lambda part, ref, date, who, r: dict(part=part, reference=ref, date=date, attribution=who, rights=r); V = ", viewed as reference, photograph not redistributed"
json.dump(dict(id=lid, name=B.J["name"], longitude=round(lo, 7), latitude=round(la, 7), height_basis="measured", model="model.glb", sources=[
 src("Deck height, centreline, width, rails, lamp positions, south pier positions", "USGS 3DEP lidar PA_AllentownOrthoLidar_D24", "2024-01-01", "U.S. Geological Survey", "Public domain"), src("Ends of the road line and stable ID, way "+B.ID, "OpenStreetMap", "2026-12-22", "OpenStreetMap contributors", "ODbL 1.0"),
 src("Arch form, twin ribs, arcade, pier shape", "HAER PA,39-ALLEN,8-1, Library of Congress", "1997-01-01", "Historic American Engineering Record", "Public domain"+V), src("Arch form and concrete colour", "File:2007 - South Eighth Street Viaduct.jpg, Wikimedia Commons", "2007-01-01", "Uploader on Wikimedia Commons", "Public domain"+V), src("Present condition", "2019 South Side - Eighth Street Bridge, Wikimedia Commons", "2019-04-06", "Atwngirl", "CC BY-SA 4.0"+V)],
 alignment=[dict(point="Centreline, north third, stations 50 to 200 m", offset_m=cen[0]), dict(point="Centreline, middle third, stations 200 to 350 m", offset_m=cen[1]), dict(point="Centreline, south third, stations 350 to 535 m", offset_m=cen[2]), dict(point="Lamp posts over the main piers, largest offset along the deck", offset_m=max(v for v in lamp if v is not None))],
 notes=f"Offsets are horizontal and use the same 2024 lidar the model was fitted to. Against 2019 lidar, not used here, the deck differs by {chk['deck_vs_2019_independent']['median_m']} m median. Ground beside the piers differs from 2024 ground returns by {bank['north']['median_m']} m north, {bank['valley']['median_m']} m in the valley and {bank['south']['median_m']} m south. Arch rise, rib and pier thickness, arcade spacing, north approach piers and the last 52 m at the south end are inferred. Days in the 2024, 1997 and 2007 dates are placeholders."), open(f"{d}/manifest.json", "w"), indent=1); print(lid, round(size/1e6, 2), "MB")
