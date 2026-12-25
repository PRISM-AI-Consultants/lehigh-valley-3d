// Trees outside the three city centres: measured spots from the 2019 lidar in 1 km squares that load around you.
// Each square becomes one more set for the tree drawing in main.js, so walking into trunks and the near, detailed crowns just work.
import {trees as file} from './lvb.js';
export function initGroves({THREE,cam,ctl,groundAt,state,LOW,E0,N0,flying,make,sets,changed}){
 const Q=1000,R=LOW?1300:2300,OFF=LOW?1100:1700,have=new Map();let index=null,asked=false,live=0,at=null,seen=0;
 const ask=()=>{if(asked)return;asked=true;file('index.json').then(r=>r.json()).then(j=>{index=new Set();for(const x in j)for(const y of j[x])index.add(x+'_'+y);at=null;state.dirty=true}).catch(()=>setTimeout(()=>asked=false,20000))};
 async function get(k,i,j){live++;const s={set:null};have.set(k,s);try{const r=await file(k+'.bin'),b=await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(),n=b.byteLength/8|0,x=new Uint16Array(b,0,n),y=new Uint16Array(b,n*2,n),g=new Uint16Array(b,n*4,n),h=new Uint8Array(b,n*6,n),w=new Uint8Array(b,n*7,n),T=new Float32Array(n*5);
   for(let q=0;q<n;q++){T[q*5]=i*Q-E0+x[q]/10;T[q*5+1]=g[q]/10-.15;T[q*5+2]=N0-j*Q-y[q]/10;T[q*5+3]=h[q]/5;T[q*5+4]=w[q]/20}
   if(have.get(k)===s){s.set=make(T,i*Q+Q/2-E0,N0-j*Q-Q/2,Q/2);changed()}}catch(e){s.bad=true}finally{live--;at=null}}
 const api=()=>{const c=cam.position;api.need=0;if(!state.trees)return;const h=c.y-(groundAt(c.x,c.z)??100);if(h>OFF){if(have.size){for(const s of have.values())if(s.set)drop(s);have.clear();changed()}at=null;return}
  ask();if(!index||flying())return;const dx=ctl.target.x-c.x,dz=ctl.target.z-c.z,d=Math.hypot(dx,dz)||1,f=Math.min(d,R*.45)/d,x=c.x+dx*f,z=c.z+dz*f;api.need=live;if(at&&!live&&Math.hypot(x-at[0],z-at[1])<80)return;
  const L=[];for(let i=Math.floor((x+E0-R)/Q);i*Q<x+E0+R;i++)for(let j=Math.floor((N0-z-R)/Q);j*Q<N0-z+R;j++){const k=i+'_'+j,D=Math.hypot(i*Q+500-E0-x,N0-j*Q-500-z);if(D<R&&index.has(k)&&!have.has(k))L.push([D,k,i,j])}
  L.sort((a,b)=>a[0]-b[0]);for(const[,k,i,j]of L){if(live>=4)break;get(k,i,j)}api.need=live;
  let cut=false;for(const[k,s]of have){const[i,j]=k.split('_').map(Number);if(Math.hypot(i*Q+500-E0-x,N0-j*Q-500-z)>R*1.35){if(s.set)drop(s);have.delete(k);cut=true}}if(cut)changed();if(!live)at=[x,z]};
 function drop(s){const i=sets.indexOf(s.set);if(i>=0)sets.splice(i,1);s.set.lo.removeFromParent();s.set.lo.dispose();s.set=null}
 api.need=0;Object.defineProperty(api,'count',{get:()=>[...have.values()].reduce((a,s)=>a+(s.set?.n||0),0)});return api}
