// Tile loader. Each .lvb file is gzip( u32 header length, JSON header, arrays ).
// When you run the project without the 200+ MB of tiles, missing ones come from the public site.
const LOCAL=/^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname),REMOTE=window.LV_SITE?window.LV_SITE+'/tiles/':'';
const TY={i2:Int16Array,u2:Uint16Array,u1:Uint8Array,i1:Int8Array,f4:Float32Array,u4:Uint32Array};
export const BASE='/tiles/';
// The full-detail ground photos (about 700 MB) work the same way.
const side=d=>async f=>{let r=await fetch(d+f);if(!r.ok&&LOCAL&&window.LV_SITE)r=await fetch(window.LV_SITE+d+f);if(!r.ok)throw new Error(d+f+' '+r.status);return r};
export const photo=side('/photo/'),trees=side('/trees/');
// Undo the lossless packing: bytes grouped by place value, each value stored as the change from the previous vertex.
function unpack(s,T,n,st){const w=T.BYTES_PER_ELEMENT,u=new(w===4?Uint32Array:w===2?Uint16Array:Uint8Array)(n);
 if(w===4)for(let i=0,a=n,b=2*n,c=3*n;i<n;i++)u[i]=s[i]|s[a+i]<<8|s[b+i]<<16|s[c+i]<<24;else if(w===2)for(let i=0;i<n;i++)u[i]=s[i]|s[n+i]<<8;else u.set(s);
 if(st)for(let i=st;i<n;i++)u[i]+=u[i-st];return new T(u.buffer)}
async function get(f){for(let i=0;;i++){try{let r=await fetch(BASE+f);if(!r.ok&&LOCAL&&REMOTE)r=await fetch(REMOTE+f);if(r.ok)return r;if(r.status===404)throw Object.assign(new Error('missing '+f),{fatal:1});throw new Error(f+' '+r.status)}catch(e){if(e.fatal||i>=3)throw e;await new Promise(o=>setTimeout(o,600*2**i))}}}
export async function load(name){
 const r=await get(name+'.lvb'),raw=await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
 const hl=new DataView(raw).getUint32(0,true),h=JSON.parse(new TextDecoder().decode(new Uint8Array(raw,4,hl))),o=4+hl,a={},b={};
 for(const k in h.a){const[t,p,n,st]=h.a[k];a[k]=st===undefined?new TY[t](raw,o+p,n):unpack(new Uint8Array(raw,o+p,n*TY[t].BYTES_PER_ELEMENT),TY[t],n,st)}
 for(const k in h.b){const[p,n]=h.b[k];b[k]=new Blob([new Uint8Array(raw,o+p,n)])}
 return{meta:h.meta,a,b};
}
export async function image(f){return createImageBitmap(await(await get(f)).blob(),{imageOrientation:'none',premultiplyAlpha:'none',colorSpaceConversion:'none'})}
export const bitmap=b=>createImageBitmap(b,{imageOrientation:'none',premultiplyAlpha:'none',colorSpaceConversion:'none'});
