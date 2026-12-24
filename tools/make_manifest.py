import re,base64,io,sys
from PIL import Image
s=open(sys.argv[1]).read(); out=sys.argv[2]
for k in('season','county'):
    m=re.search(k+r':(?:\{[^}]*?"img": )?"data:image/png;base64,([^"]+)"',s); im=Image.open(io.BytesIO(base64.b64decode(m[1]))); im.save(f'{out}/{k}.webp',lossless=True,method=6); print(k,im.size,im.mode)
    s=s.replace('data:image/png;base64,'+m[1],k+'.webp')
open(f'{out}/manifest.js','w').write(s); print(len(s))
