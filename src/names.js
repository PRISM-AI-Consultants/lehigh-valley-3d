// Names on the map: towns, public places and streets, drawn on a light canvas over the 3D view.
import {t} from './i18n.js';
export const KINDS={p:'#5f8a3a',s:'#d8a13a',l:'#3f7fa8',a:'#a4527c',h:'#c4452a',w:'#7a6a9a',f:'#c4452a',m:'#d8783a'};
export function initNames(o){
 const{THREE,cam,ctl,groundAt,walk,E0,N0,LOW}=o,cv=document.createElement('canvas'),g=cv.getContext('2d');cv.id='names';cv.setAttribute('aria-hidden','true');document.querySelector('#app').after(cv);
 let P=null,on=true,only='',boxes=[],W=0,H=0,last='',busy=0;const v=new THREE.Vector3(),w={};
 const get=(u)=>fetch(u).then(r=>{if(!r.ok)throw 0;return r.json()});
 let pp=null;const places=()=>pp??=get('/places.json').then(a=>{P=a;last='';return a}).catch(()=>{pp=null;return[]});
 // streets come in 4 km squares, loaded around wherever you are
 const C=new Map(),Q=new Map(),G=new Map();let list=null,version=0;const sq=(X,Z)=>[Math.floor((X+E0)/4000),Math.floor((N0-Z)/4000)];
 async function cell(a,b){const k=a+'_'+b;list??=get('/streets/index.json').then(l=>new Set(l));try{if(!(await list).has(k))return}catch(e){list=null;throw e}
  const{n,w}=await get(`/streets/${k}.json`),O=[a*4000-E0,N0-b*4000],W=[];for(const r of w){const P=new Float32Array(r.length-4);let x=0,y=0,x0=1e9,x1=-1e9,z0=1e9,z1=-1e9;for(let i=4;i<r.length;i+=2){x+=r[i];y+=r[i+1];const X=O[0]+x/10,Z=O[1]-y/10;P[i-4]=X;P[i-3]=Z;x0=Math.min(x0,X);x1=Math.max(x1,X);z0=Math.min(z0,Z);z1=Math.max(z1,Z)}W.push({n:r[0]<0?'':n[r[0]],w:r[1]/10,side:r[2],big:r[3],P,x0,x1,z0,z1})}
  C.set(k,W);const at=new Map();for(const r of [...W].sort((p,q)=>q.P.length-p.P.length)){if(!r.n)continue;let run=70;const P=r.P,A=at.get(r.n)||[];if(!A.length)at.set(r.n,A);for(let i=2;i<P.length;i+=2){const dx=P[i]-P[i-2],dz=P[i+1]-P[i-1],d=Math.hypot(dx,dz);let u=run;for(;u<=d||u<140&&i===P.length-2&&!A.length;u+=140){const k_=Math.min(u/d,.5+(u<=d?.5:0)),X=P[i-2]+dx*k_,Z=P[i-1]+dz*k_;if(sq(X,Z).join('_')===k&&!A.some(q=>Math.hypot(q[0]-X,q[1]-Z)<85)){A.push([X,Z]);const g_=(X>>9)+'_'+(Z>>9),a_=G.get(g_)||[];if(!a_.length)G.set(g_,a_);a_.push([r.n,X,Z,r.big])}}run=u-d}}
  version++;last=''}
 function ensure(X,Z,r=900){const[a0,b1]=sq(X-r,Z-r),[a1,b0]=sq(X+r,Z+r),J=[];for(let a=a0;a<=a1;a++)for(let b=b0;b<=b1;b++){const k=a+'_'+b;if(!Q.has(k))Q.set(k,cell(a,b).catch(()=>{setTimeout(()=>Q.delete(k),4000)}));J.push(Q.get(k))}return Promise.all(J)}
 const within=(x0,z0,x1,z1)=>{const o=[],[a0,b1]=sq(x0,z0),[a1,b0]=sq(x1,z1);for(let a=a0;a<=a1;a++)for(let b=b0;b<=b1;b++)for(const w of C.get(a+'_'+b)||[])if(w.x1>x0-12&&w.x0<x1+12&&w.z1>z0-12&&w.z0<z1+12)o.push(w);return o};
 const around=(X,Z,r)=>{const o=[];for(let a=(X-r)>>9;a<=(X+r)>>9;a++)for(let b=(Z-r)>>9;b<=(Z+r)>>9;b++){const c=G.get(a+'_'+b);if(c)o.push(...c)}return o};
 // the closest street line to a point, not the closest label
 function nearest(X,Z,max=110,ok=w=>w.n){let b=max,h=null;for(const w of within(X-max,Z-max,X+max,Z+max)){if(!ok(w)||X<w.x0-b||X>w.x1+b||Z<w.z0-b||Z>w.z1+b)continue;const P=w.P;for(let i=2;i<P.length;i+=2){const dx=P[i]-P[i-2],dz=P[i+1]-P[i-1],k=Math.min(1,Math.max(0,((X-P[i-2])*dx+(Z-P[i-1])*dz)/(dx*dx+dz*dz||1))),x=P[i-2]+dx*k,z=P[i-1]+dz*k,d=Math.hypot(X-x,Z-z);if(d<b){b=d;h={n:w.n,w:w.w,d,x,z,yaw:Math.atan2(dx,-dz)}}}}return h}
 // crossing a side street doesn't change the name until you have really left the first one
 function street(X,Z,max=110,was=''){if(was&&nearest(X,Z,14,w=>w.n===was))return was;return nearest(X,Z,max)?.n||''}
 const onRoad=(X,Z,pad=.6)=>{const h=nearest(X,Z,16,()=>true);return!!h&&h.d<h.w/2+pad};
 const along=(name,X,Z)=>nearest(X,Z,900,w=>w.n===name);
 const S=[[17,800],[14.5,700],[12.5,700],[12.5,600],[12,600]];
 function draw(){
  const nW=innerWidth,nH=innerHeight,p=Math.min(devicePixelRatio,2);if(nW!==W||nH!==H||cv.width!==Math.round(nW*p)){W=nW;H=nH;cv.width=Math.round(W*p);cv.height=Math.round(H*p);last=''}
  const e=cam.matrixWorldInverse.elements,key=[on,only,walk.on,document.body.className,...['#nav','#info','#guest'].map(i=>document.querySelector(i).hidden),cam.fov,...e].map(q=>+q===q?q.toFixed(3):q).join();if(key===last)return;last=key;g.setTransform(p,0,0,p,0,0);g.clearRect(0,0,W,H);boxes=[...document.querySelectorAll('.p:not([hidden])')].map(e=>e.getBoundingClientRect()).filter(r=>r.width).map(r=>[r.left,r.top,r.right,r.bottom,{tier:9}]);if(walk.on||!on&&!only)return;
  if(!P){places();return}
  const alt=Math.max(cam.position.y-(groundAt(cam.position.x,cam.position.z)??100),2),D=Math.max(alt,cam.position.distanceTo(ctl.target)*.6);if(D<1500)ensure(ctl.target.x,ctl.target.z,Math.min(D*2,1300));
  const C=[],pr=[0,1e6,1],push=(name,x,z,tier,k,far,pri)=>{const dx=x-cam.position.x,dz=z-cam.position.z,d=Math.hypot(dx,dz);if(d>far)return;C.push([name,x,z,tier,k,d,pri+d/far])};
  const T1=D<30000,T2=D<4200,T3=D<900;
  for(const r of P){const tr=r[4];if(tr===4)break;const x=r[2]-E0,z=N0-r[3];if(only){if(tr<2)push(r[0],x,z,tr,'',60000,tr);else if(tr===3&&(r[5]===only||only==='l'&&r[5]==='m'))push(r[0],x,z,3,r[5],Math.max(D*7,2500),.5);continue}
   if(tr===0&&D>350)push(r[0],x,z,0,'',90000,0);else if(tr===1&&T1&&D>250)push(r[0],x,z,1,'',D*9,1);else if(tr===2&&T2&&D>150)push(r[0],x,z,2,'',D*4,3);else if(tr===3&&T3&&r[5]!=='w'&&r[5]!=='r')push(r[0],x,z,3,r[5],Math.max(D*4,500),'psla'.includes(r[5])?2:3.2)}
  if(!only&&D<700){for(const q of around(ctl.target.x,ctl.target.z,Math.min(D*4,1300)))push(q[0],q[1],q[2],4,'',Math.max(D*3.2,330),q[3]?2.6:3.6)}
  C.sort((a,b)=>a[6]-b[6]);const max=only?(LOW?26:48):LOW?16:30,used=new Map();let n=0;g.textAlign='center';g.textBaseline='middle';g.lineJoin='round';
  for(const[name,x,z,tier,k,d]of C){if(n>=max)break;const u=used.get(name);if(u&&(tier===4?u.some(q=>Math.hypot(q[0]-x,q[1]-z)<Math.max(420,D*1.5)):1))continue;
   const y=(groundAt(x,z)??100)+(tier===4?3:tier===3?16:30);v.set(x,y,z).project(cam);if(Math.abs(v.x)>1.02||Math.abs(v.y)>1.02)continue;v.set(x,y,z).applyMatrix4(cam.matrixWorldInverse);if(v.z>-1)continue;
   v.set(x,y,z).project(cam);const X=(v.x+1)/2*W,Y=(1-v.y)/2*H,[fs,fw]=S[tier];g.font=`${fw} ${fs}px Jakarta, system-ui, sans-serif`;const tw=w[tier+name]??=g.measureText(name).width,dot=k?14:0,b=[X-tw/2-dot-5,Y-fs*.75,X+tw/2+5,Y+fs*.75];
   if(b[0]<4||b[2]>W-4||b[1]<4||b[3]>H-34||boxes.some(q=>b[0]<q[2]+4&&b[2]>q[0]-4&&b[1]<q[3]+3&&b[3]>q[1]-3))continue;
   b.push({name,x,z,tier,k});boxes.push(b);u?u.push([x,z]):used.set(name,[[x,z]]);n++;
   g.lineWidth=tier===4?3:4;g.strokeStyle='rgba(16,30,28,.82)';g.fillStyle=tier===4?'#f3e7c4':'#fffdf6';g.strokeText(name,X,Y);g.fillText(name,X,Y);
   if(k){g.beginPath();g.arc(X-tw/2-9,Y,5,0,7);g.fillStyle=KINDS[k];g.fill();g.lineWidth=2;g.strokeStyle='#fffdf6';g.stroke()}}}
 const hit=(x,y)=>boxes.find(b=>b[4].tier===3&&x>=b[0]-3&&x<=b[2]+3&&y>=b[1]-6&&y<=b[3]+6)?.[4];
 const closest=(X,Z,max=160)=>{let b=max,n=null;for(const r of P||[]){if(r[4]!==3)continue;const d=Math.hypot(r[2]-E0-X,N0-r[3]-Z);if(d<b){b=d;n=r}}return n};
 return{draw,hit,street,nearest,onRoad,along,within,ensure,closest,places,get version(){return version},get shown(){return boxes.filter(b=>b[4].tier<9).map(b=>b[4].name)},set on(q){on=q;last=''},set only(q){only=q;last=''},get only(){return only}}}
