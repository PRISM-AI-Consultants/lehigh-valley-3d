"""Proves packed tiles hold exactly the same numbers as the master. Usage: check_tiles.py SRC_TILES OUT_DIR [name ...]"""
import base64,gzip,json,struct,sys,glob,os,numpy as np
src,out=sys.argv[1:3]; W={'i2':2,'u2':2,'u1':1,'i1':1,'f4':4,'u4':4}
def hd(r): n=struct.unpack('<I',r[:4])[0]; return json.loads(r[4:4+n]),4+n
fs=[f for f in glob.glob(out+'/*.lvb') if not sys.argv[3:] or os.path.basename(f)[:-4] in sys.argv[3:]]; bad=0
for f in fs:
    s=open(f'{src}/{os.path.basename(f)[:-4]}.js').read(); a=gzip.decompress(base64.b64decode(s[s.index('","')+3:s.rindex('"')])); b=gzip.decompress(open(f,'rb').read())
    (h,o),(g,q)=hd(a),hd(b); ok=h['meta']==g['meta'] and q%4==0 and h['a'].keys()==g['a'].keys() and h['b'].keys()==g['b'].keys()
    for k,(t,p,c) in h['a'].items():
        r=g['a'][k]; x=np.frombuffer(b,'u1',c*W[t],q+r[1])
        if len(r)>3:
            u=x.reshape(W[t],-1).T.copy().view('<u%d'%W[t]).reshape(-1); st=r[3]
            if st:
                m=-len(u)%st; u=np.cumsum(np.r_[u,np.zeros(m,u.dtype)].reshape(-1,st),axis=0,dtype=u.dtype).reshape(-1)[:len(u)]
            x=u.view('u1')
        ok&=x.tobytes()==a[o+p:o+p+c*W[t]]
    if not ok: bad+=1; print('DIFFERENT',f)
print(len(fs),'tiles checked,',bad,'different'); sys.exit(bool(bad))
