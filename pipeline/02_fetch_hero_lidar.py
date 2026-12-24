"""Download essential 2024 USGS lidar tiles (PA_AllentownOrthoLidar_D24, public domain), most important first,
using resumable parallel byte ranges because the USGS file server is slow per connection."""
import json, os, sys, requests, concurrent.futures as cf, time
from lvconfig import *
ORDER = sys.argv[1:] or ["476013", "466001", "475916", "465904"]
idx = {r['u'].split('_')[-1][:6]: r for r in json.load(open(f"{CACHE}/d24_index.json"))}
out = f"{CACHE}/d24"; os.makedirs(out, exist_ok=True); PART = 4 << 20
def part(a):
    r, i, f, done = a
    lo, hi = i*PART, min((i+1)*PART, r['size'])-1
    for k in range(8):
        try:
            b = requests.get(r['u'], headers={**UA, "Range": f"bytes={lo}-{hi}"}, timeout=(10, 40)).content
            if len(b) == hi-lo+1:
                with open(f, "r+b") as o: o.seek(lo); o.write(b)
                with open(f+".parts", "a") as o: o.write(f"{i}\n")
                return True
        except Exception: time.sleep(1+k)
    return False
for n in ORDER:
    r = idx[n]; f = f"{out}/{os.path.basename(r['u'])}"; t = time.time()
    if os.path.exists(f) and os.path.getsize(f) == r['size'] and not os.path.exists(f+".parts"): print(n, "have", flush=True); continue
    if not os.path.exists(f+".parts"):
        have = os.path.getsize(f)//PART if os.path.exists(f) else 0
        open(f+".parts", "w").write("".join(f"{i}\n" for i in range(have)))
        with open(f, "ab") as o: o.truncate(have*PART); o.truncate(r['size'])
    done = {int(x) for x in open(f+".parts").read().split()}
    todo = [i for i in range((r['size']+PART-1)//PART) if i not in done]
    with cf.ThreadPoolExecutor(16) as ex: ok = all(ex.map(part, [(r, i, f, done) for i in todo]))
    if ok: os.remove(f+".parts")
    print(n, ok, round(r['size']/1e6), "MB", round(time.time()-t), "s", flush=True)
