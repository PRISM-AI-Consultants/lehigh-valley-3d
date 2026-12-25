// Full-detail aerial photo near the camera. Squares of 600 m load as you move and are painted onto one canvas that follows you.
import {photo} from './lvb.js';
export function initPhoto({THREE,cam,ctl,walk,groundAt,state,U,LOW,E0,N0,flying}){
 const Q=600,n=LOW?1280:2560,span=n*.6,cv=document.createElement('canvas');cv.width=cv.height=n;const g=cv.getContext('2d'),tex=new THREE.CanvasTexture(cv);tex.flipY=false;tex.colorSpace=THREE.SRGBColorSpace;tex.anisotropy=8;
 let index=null,asked=false,at=0,last='',X=0,Z=0;const sq=new Map();let live=0;
 const ask=()=>{if(asked)return;asked=true;photo('index.json').then(r=>r.json()).then(j=>{index=new Set();for(const x in j)for(const y of j[x])index.add(x+'_'+y);last='';state.dirty=true}).catch(()=>{setTimeout(()=>asked=false,20000)})};
 const get=k=>{let s=sq.get(k);if(s){s.t=performance.now();return s}if(live>=4)return null;s={t:performance.now(),im:null};sq.set(k,s);live++;photo(k+'.webp').then(r=>r.blob()).then(b=>createImageBitmap(b)).then(i=>{s.im=i;state.dirty=true},()=>{s.bad=true}).finally(()=>live--);
  if(sq.size>(LOW?14:26)){const old=[...sq].filter(([,v])=>v.im&&v.t<performance.now()-4000).sort((a,b)=>a[1].t-b[1].t);for(const[k2,v]of old.slice(0,sq.size-(LOW?14:26))){v.im.close();sq.delete(k2)}}return s};
 const api=()=>{const c=cam.position,h=c.y-(groundAt(c.x,c.z)??100);api.need=0;if(h>1100){if(U.fineRect.value.w){U.fineRect.value.w=0;state.dirty=true}return}
  ask();if(!index||flying())return;
  // look a little ahead: from the air you see what is in front of you, not what is below
  const dx=ctl.target.x-c.x,dz=ctl.target.z-c.z,d=Math.hypot(dx,dz)||1,f=walk.on?0:Math.min(d,span*.3)/d,x=Math.round((c.x+dx*f)/120)*120-span/2,z=Math.round((c.z+dz*f)/120)*120-span/2;
  const E=x+E0,N=N0-z,S=[];for(let i=Math.floor(E/Q);i*Q<E+span;i++)for(let j=Math.floor((N-span)/Q);j*Q<N;j++){const k=i+'_'+j;if(index.has(k))S.push([k,i*Q-E0,N0-(j+1)*Q])}
  S.sort((a,b)=>Math.hypot(a[1]+300-c.x,a[2]+300-c.z)-Math.hypot(b[1]+300-c.x,b[2]+300-c.z));
  let key=x+','+z;const R=[];for(const s of S){const q=get(s[0]);if(q?.im){R.push([q.im,s]);key+=' '+s[0]}else if(!q?.bad)api.need++}
  if(key===last||api.need&&performance.now()-at<700)return;last=key;at=performance.now();g.clearRect(0,0,n,n);for(const[im,s]of R)g.drawImage(im,Math.round((s[1]-x)/.6),Math.round((s[2]-z)/.6));
  tex.needsUpdate=true;U.tFine.value=tex;U.fineRect.value.set(x,z,1/span,1);state.dirty=true};
 api.need=0;return api}
