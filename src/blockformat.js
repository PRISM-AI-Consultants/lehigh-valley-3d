// One block = one small JSON record. This file is the only gate: share links, saved drafts and submitted blocks all pass through clean().
export const PIECES={ // id: [label, group, size kind, min, max, start]
 tree:['Shade tree','Green','scale',.5,2,1],pine:['Evergreen','Green','scale',.5,2,1],flowers:['Flower bed','Green','scale',.5,3,1],garden:['Garden beds','Green','scale',.5,2,1],picnic:['Picnic table','Green','scale',.8,1.5,1],
 bench:['Bench','Street','scale',.8,1.5,1],lamp:['Street lamp','Street','scale',.7,1.5,1],bikes:['Bike rack','Street','scale',.8,1.5,1],bus:['Bus shelter','Street','scale',.8,1.5,1],crossing:['Crosswalk','Street','scale',.5,2,1],books:['Little library','Street','scale',.8,1.5,1],
 play:['Playground','Play','scale',.7,2,1],court:['Ball court','Play','scale',.5,1.5,1],soccer:['Soccer pitch','Play','scale',.5,2,1],fountain:['Fountain','Play','scale',.5,2.5,1],stage:['Stage','Play','scale',.6,2,1],
 market:['Market tent','Food','scale',.7,2,1],truck:['Food truck','Food','scale',.8,1.5,1],cafe:['Cafe table','Food','scale',.8,1.5,1],
 house:['House','Buildings','floors',1,3,2],shop:['Shop','Buildings','floors',1,4,2],homes:['Apartments','Buildings','floors',2,14,5],glass:['Greenhouse','Buildings','scale',.6,2.5,1],
 mural:['Mural wall','Art','scale',.6,3,1],arch:['Gateway arch','Art','scale',.6,2.5,1],solar:['Solar canopy','Art','scale',.6,2,1]};
// Starter ideas: [label, picture, pieces]. Each piece is [id, x, z, turn, size, paint] in metres from the spot people tap.
export const IDEAS={
 park:['Pocket park','fountain',[['fountain',0,0,0,.8,3],['tree',-8,-7,0,1.1,0],['tree',8,-7,40,1,0],['tree',-8.5,7,80,.95,0],['tree',8.5,7,10,1.15,0],['bench',-4.6,0,90,1,0],['bench',4.6,0,270,1,0],['bench',0,-4.8,0,1,0],['flowers',-4.5,-7.5,0,1,0],['flowers',4.5,-7.5,0,1,1],['lamp',-5.5,5.5,0,1,0],['lamp',5.5,5.5,0,1,0],['books',5,-4.8,0,1,3]]],
 fair:['Street market','market',[['market',-9,-3,0,1,0],['market',-4.5,-3,0,1,1],['market',0,-3,0,1,2],['market',4.5,-3,0,1,3],['market',9,-3,0,1,5],['truck',-8,6,90,1,1],['cafe',-1.5,5,0,1,0],['cafe',2.5,6.5,40,1,3],['cafe',6,4.8,80,1,1],['arch',0,11,0,1,3],['lamp',-11.5,1.5,0,1,0],['lamp',11.5,1.5,0,1,0]]],
 grow:['Community garden','garden',[['garden',-4,-4,0,1,0],['garden',-4,3.5,0,1,2],['glass',7,-3,0,.9,3],['picnic',5,6,0,1,0],['tree',-10,-6,0,.8,0],['tree',10.5,6.5,30,.9,0],['flowers',-4,8.5,0,1.3,1],['bikes',9.5,3,0,1,3],['books',1.5,8,0,1,0]]],
 lot:['Play lot','play',[['play',0,0,0,1,0],['bench',-8,-2.5,90,1,0],['bench',-8,2.5,90,1,0],['picnic',9,-3,90,1,0],['tree',-8.5,-7,0,1,0],['tree',9,5,50,1.1,0],['tree',0,-9,20,1,0],['mural',0,-6.6,0,1,3],['lamp',7.5,.5,0,1,0]]],
 corner:['Main street corner','shop',[['shop',-9,-2,0,3,0],['shop',0,-2,0,2,1],['homes',16,-2.5,0,4,6],['tree',-10,8,0,.7,0],['tree',-1,8,40,.7,0],['tree',9,8,80,.7,0],['tree',21,8,20,.7,0],['cafe',-6,6.8,0,1,0],['cafe',3,6.8,30,1,1],['bench',14,7,180,1,0],['bikes',-3.5,8.6,90,1,3],['bus',26,9.5,180,1,3],['lamp',5.5,8.8,0,1,0]]]};
export const PAINT=['#b4553a','#d8a13a','#6f8f4e','#2f7d8c','#35557f','#8b4a6b','#e4dccb','#4a4f4c'];
export const MAX_ITEMS=150,REACH=250,BOUNDS=[424000,4472000,496000,4536000];
const num=(v,lo,hi,step=1)=>{v=Number(v);if(!Number.isFinite(v))throw new Error('Not a number');return Math.round(Math.min(Math.max(v,lo),hi)/step)*step};
const r1=v=>Math.round(v*100)/100;
const text=(s,n)=>typeof s==='string'?s.normalize('NFC').replace(/[\u0000-\u001f\u007f-\u009f\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]/g,' ').replace(/\s+/g,' ').trim().slice(0,n):'';
/** Returns a new, safe block or throws. Unknown keys are dropped. */
export function clean(b){
 if(!b||typeof b!=='object'||b.v!==1)throw new Error('This is not a version 1 block');
 if(!Array.isArray(b.at)||b.at.length!==2)throw new Error('The block has no location');
 const[x0,y0,x1,y1]=BOUNDS,E=Math.round(Number(b.at[0])),N=Math.round(Number(b.at[1]));
 if(!(E>=x0&&E<=x1&&N>=y0&&N<=y1))throw new Error('The block is outside the map');
 if(!Array.isArray(b.items)||b.items.length>MAX_ITEMS)throw new Error(`A block holds up to ${MAX_ITEMS} pieces`);
 const items=b.items.map(i=>{if(!Array.isArray(i)||typeof i[0]!=='string'||!Object.hasOwn(PIECES,i[0]))throw new Error('Unknown piece');const p=PIECES[i[0]];
  return[i[0],r1(num(i[1],-REACH,REACH,.1)),r1(num(i[2],-REACH,REACH,.1)),r1(num(i[3]??0,0,250,.1)),((num(i[4]??0,-36e4,36e4)%360)+360)%360,r1(num(i[5]??p[5],p[3],p[4],p[2]==='floors'?1:.05)),num(i[6]??0,0,PAINT.length-1)]});
 const gone=(Array.isArray(b.gone)?b.gone:[]).slice(0,20).map(g=>{if(!Array.isArray(g)||!/^L1_\d{3}_\d{4}$/.test(g[0]))throw new Error('Unknown building');return[g[0],num(g[1],0,1e5)]});
 return{v:1,name:text(b.name,48),by:text(b.by,32),note:text(b.note,240),at:[E,N],items,gone}}
const b64=u=>{let s='';for(const c of u)s+=String.fromCharCode(c);return btoa(s).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'')};
const un64=s=>Uint8Array.from(atob(s.replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0));
const pipe=async(u,t,cap)=>{const r=new Blob([u]).stream().pipeThrough(t).getReader(),o=[];let n=0;for(;;){const{done,value}=await r.read();if(done)break;n+=value.length;if(cap&&n>cap){r.cancel();throw new Error('That link is too large')}o.push(value)}const a=new Uint8Array(n);let p=0;for(const c of o){a.set(c,p);p+=c.length}return a};
export async function encode(b){return b64(await pipe(new TextEncoder().encode(JSON.stringify(clean(b))),new CompressionStream('deflate-raw')))}
export async function decode(s){if(typeof s!=='string'||s.length>12000||!/^[\w-]+$/.test(s))throw new Error('That link is not a block');return clean(JSON.parse(new TextDecoder().decode(await pipe(un64(s),new DecompressionStream('deflate-raw'),65536))))}
