"""Turn the offline script tiles into small binary tiles for the web. Usage: pack_tiles.py SRC_TILES OUT_DIR
Same container (length, JSON header, arrays), but photos become WebP and base64 is dropped."""
import base64,gzip,zlib,io,json,struct,sys,glob,os
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
src,out=sys.argv[1:3]; only=sys.argv[3:]  # optional tile names
def one(f):
    name=os.path.basename(f)[:-3]; dst=os.path.join(out,name+'.lvb')
    s=open(f).read(); raw=gzip.decompress(base64.b64decode(s[s.index('","')+3:s.rindex('"')]))
    n=struct.unpack('<I',raw[:4])[0]; h=json.loads(raw[4:4+n]); o=4+n
    body=bytearray(); A={}; B={}
    def put(b):
        while len(body)%8: body.append(0)
        p=len(body); body.extend(b); return p
    W={'i2':2,'u2':2,'u1':1,'i1':1,'f4':4,'u4':4}
    for k,(t,p,c) in h['a'].items():
        a=np.frombuffer(raw,'<'+t,c,o+p)
        if c<2000: A[k]=[t,put(a.tobytes()),c]; continue
        # lossless: try a few layouts (change from an earlier value, bytes grouped by place value), keep the smallest
        u=a.view('<u%d'%W[t]); best=(len(zlib.compress(a.tobytes(),6)),a.tobytes(),None)
        for st in ([0] if t=='f4' else [0,1,2,3,4,6]):
            d=u
            if st: d=u.copy(); d[st:]-=u[:-st]
            y=d.view('u1').reshape(-1,W[t]).T.tobytes(); z=len(zlib.compress(y,6))
            if z<best[0]: best=(z,y,st)
        A[k]=[t,put(best[1]),c]+([] if best[2] is None else [best[2]])
    for k,(p,c) in h['b'].items():
        d=raw[o+p:o+p+c]; im=Image.open(io.BytesIO(d)); b=io.BytesIO()
        if d[:2]==b'\xff\xd8': im.save(b,'WEBP',quality=78 if name.startswith('T_L0') else 80,method=4)
        else: im.save(b,'WEBP',lossless=True,quality=60,method=3,exact=True)
        nb=b.getvalue(); nb=nb if len(nb)<len(d) else d
        B[k]=[put(nb),len(nb)]
    hd=json.dumps({'meta':h['meta'],'a':A,'b':B},separators=(',',':')).encode()
    hd+=b' '*((-4-len(hd))%8)
    z=gzip.compress(struct.pack('<I',len(hd))+hd+bytes(body),9,mtime=0)
    open(dst,'wb').write(z); return len(z)
fs=sorted(f for f in glob.glob(src+'/*.js') if not f.endswith('manifest.js') and (not only or os.path.basename(f)[:-3] in only))
with ThreadPoolExecutor(3) as ex: r=list(ex.map(one,fs))
print(len(r),'tiles',round(sum(r)/1e6,1),'MB, largest',round(max(r)/1e6,2),'MB')
