"""Check a proposed landmark locally. This never runs or imports the submitted model."""
import datetime,json,math,re,struct,sys
from pathlib import Path

def need(ok,why):
    if not ok: raise ValueError(why)
def label(s):
    return isinstance(s,str) and bool(s.strip())
def number(v):
    return type(v) in (float,int) and math.isfinite(v)
def check(f):
    m=json.loads(f.read_text())
    need(re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',m['id']) and label(m['name']),'Choose a stable lowercase landmark ID and name')
    x,y=m['longitude'],m['latitude']
    need(number(x) and number(y) and -76.1<x<-74.8 and 40.2<y<41.1,'Check WGS84 coordinates against the wider region')
    need(m['height_basis'] in ('measured','derived','estimated','unknown'),'Specify measured, derived, estimated or unknown height')
    need(m['sources'],'Missing source record')
    for s in m['sources']:
        need(all(label(s[k]) for k in ('part','reference','attribution','rights')),'Include sources and rights status')
        datetime.date.fromisoformat(s['date'])
    need(len({a['point'].strip() for a in m['alignment']})>=2,'Identify two distinct control points')
    for a in m['alignment']:
        need(label(a['point']) and number(a['offset_m']) and a['offset_m']>=0,'Supply measured horizontal offsets in metres')
    p=f.parent/'model.glb'
    need(m['model']==p.name and not p.is_symlink() and p.is_file(),'Use a local model.glb')
    with p.open('rb') as stream:
        magic,version,size,n,tag=struct.unpack('<4sIII4s',stream.read(20))
        need(magic==b'glTF' and version==2 and size==p.stat().st_size and tag==b'JSON' and n<=min(size-20,16777216),'Check glTF 2.0 binary header')
        doc=json.loads(stream.read(n))
        need(doc.get('meshes') and doc.get('nodes') and doc.get('scenes'),'Missing scene geometry')
        for group in ('buffers','images'):
            need(all('uri' not in entry for entry in doc.get(group,[])),'Embed dependencies in binary buffer views')
    return m['id']
if __name__=='__main__':
    try:print(check(Path(sys.argv[1])), 'passed initial structure checks. Alignment and rights review pending.')
    except (ValueError,KeyError,IndexError,OSError,TypeError,struct.error,AttributeError) as e:sys.exit('Check failed. '+str(e))
