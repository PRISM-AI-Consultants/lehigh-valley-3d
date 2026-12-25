import * as THREE from 'three';
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';
import {load,bitmap,image} from './lvb.js';
import {initBuilder} from './builder.js';
import {utmToLL,llToUtm,toScene,toUtm,E0,N0} from './geo.js';
import {terrainMaterial,terrainDepth,buildingMaterial,bridgeMaterial,treeMaterial,heroMaterials,U,skyMaterial} from './materials.js';
import {CAMERAS} from './cameras.js';
import {initNames} from './names.js';
import {initGround} from './ground.js';
import {initGroves} from './groves.js';
import {initPhoto} from './photo.js';
import {initWalls} from './walls.js';
import {t as T,HOME} from './i18n.js';
const M=window.LV_MANIFEST,$=s=>document.querySelector(s),q=new URLSearchParams(location.search);
// Phones and small tablets get lighter shadows, fewer passes and shorter detail range. ?low=1 or ?low=0 overrides.
const LOW=q.has('low')?q.get('low')!=='0':matchMedia('(pointer:coarse)').matches&&Math.min(screen.width,screen.height)<900;
let renderer;try{renderer=new THREE.WebGLRenderer({antialias:false,powerPreference:'high-performance',reversedDepthBuffer:true,preserveDrawingBuffer:true})}catch(e){document.body.classList.add('no3d');throw e}
const RZ=renderer.capabilities.reversedDepthBuffer,HALF=LOW||!renderer.extensions.has('EXT_color_buffer_float');
renderer.domElement.tabIndex=0;renderer.domElement.setAttribute('role','img');renderer.domElement.setAttribute('aria-label','3D map of the Lehigh Valley. Drag to turn, scroll or pinch to zoom.');
renderer.domElement.addEventListener('webglcontextlost',e=>{e.preventDefault();document.body.classList.add('lost')});
renderer.setPixelRatio(q.has('dpr')?+q.get('dpr'):Math.min(devicePixelRatio,LOW?1.5:2));$('#app').append(renderer.domElement);
renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFShadowMap;renderer.shadowMap.autoUpdate=false;renderer.info.autoReset=false;
renderer.toneMapping=THREE.ACESFilmicToneMapping;
const scene=new THREE.Scene(),cam=new THREE.PerspectiveCamera(40,1,1,2e5);
const ctl=new OrbitControls(cam,renderer.domElement);ctl.enableDamping=true;ctl.dampingFactor=.12;ctl.maxDistance=110000;ctl.minDistance=2;ctl.zoomToCursor=true;ctl.screenSpacePanning=false;
// ---- light
const sun=new THREE.DirectionalLight(0xffffff,3),sky=new THREE.DirectionalLight(0xffffff,0),hemi=new THREE.HemisphereLight(0xffffff,0x888070,1);
for(const l of[sun,sky]){l.castShadow=true;l.shadow.mapSize.set(LOW?2048:4096,LOW?2048:4096);scene.add(l,l.target)}
scene.add(hemi);
const dome=new THREE.Mesh(new THREE.SphereGeometry(1,48,32),skyMaterial());dome.frustumCulled=false;dome.renderOrder=-10;scene.add(dome);
const state={night:0,az:235,alt:38,style:'photo',roads:false,buildings:true,trees:true,dirty:true};window.LVstate=state;
const lerpC=(a,b,t)=>new THREE.Color(a).lerp(new THREE.Color(b),t),sunV=new THREE.Vector3(),pm=new THREE.PMREMGenerator(renderer);
let env=null;
function setSun(){
 const a=state.az*Math.PI/180,e=state.alt*Math.PI/180;sunV.set(Math.sin(a)*Math.cos(e),Math.sin(e),-Math.cos(a)*Math.cos(e));
 const t=THREE.MathUtils.smoothstep(state.alt,2,38);
 U.sunDir.value.copy(sunV);U.sunCol.value.copy(lerpC('#ff9a52','#fff1dc',t)).multiplyScalar(THREE.MathUtils.lerp(2.2,3.9,t));
 U.zenith.value.copy(lerpC('#3d5f95','#3f78c4',t)).multiplyScalar(THREE.MathUtils.lerp(.55,.95,t));U.horizon.value.copy(lerpC('#f1b98c','#c3d6e8',t)).multiplyScalar(THREE.MathUtils.lerp(.85,1.05,t));
 if(state.night){U.sunCol.value.set('#9db8e6').multiplyScalar(.52);U.zenith.value.set('#101d42').multiplyScalar(.75);U.horizon.value.set('#3d4d7a').multiplyScalar(.62)}U.night.value=state.night;
 sun.color.copy(U.sunCol.value);sun.intensity=1;
 const es=new THREE.Scene(),d=dome.clone();d.material=dome.material;d.scale.setScalar(50);d.position.set(0,0,0);es.add(d);env?.dispose();env=pm.fromScene(es,0,.1,100);scene.environment=env.texture;
 state.dirty=true;
}
// skylight as it lands on surfaces: whole-sky average keeps shadows cool, not cobalt
function skyRad(d,o){const h=Math.max(d.y,0);o.copy(U.horizon.value).lerp(U.zenith.value,Math.pow(h,.45));const g=o.r*.3+o.g*.59+o.b*.11;o.r+=(g*1.02-o.r)*.8;o.g+=(g-o.g)*.8;o.b+=(g*1.04-o.b)*.8;return o}
// ---- tiles
const tiles=new Map(),inflight=new Set();const root=new THREE.Group();scene.add(root);
const TD=terrainDepth();const SZ=[8000,4000,2000],tid=(l,x,y)=>`L${l}_${x/1000}_${y/1000}`;
function terrainMesh(d,img,mask){
 const{n,s,st,zb,x,z,l}=d.meta,w=n+2,src=d.a.h,H=new Float32Array(w*w);
 for(let r=0,k=0;r<w;r++){let v=0;for(let c=0;c<w;c++,k++){v+=src[k];H[k]=zb+v/50}}
 const nv=n*n,sk=4*n,P=new Float32Array((nv+sk*2)*3),Nn=new Int8Array((nv+sk*2)*4),h=(r,c)=>H[(r+1)*w+c+1];let hi=-1e9,lo=1e9;
 const put=(k,r,c,y)=>{P[k*3]=c*st;P[k*3+1]=y;P[k*3+2]=r*st;const dx=h(r,c-1)-h(r,c+1),dz=h(r-1,c)-h(r+1,c),m=127/Math.hypot(dx,2*st,dz);Nn[k*4]=dx*m;Nn[k*4+1]=2*st*m;Nn[k*4+2]=dz*m};
 for(let r=0,k=0;r<n;r++)for(let c=0;c<n;c++,k++){const y=h(r,c);if(y>hi)hi=y;if(y<lo)lo=y;put(k,r,c,y)}
 const m=(n-1)/2,g=[];const pos=new THREE.BufferAttribute(P,3),nor=new THREE.BufferAttribute(Nn,4,true);const drop=l==0?60:l==1?18:5;let o=nv;
 // border skirt (closes hairline cracks between detail levels)
 const sides=[i=>[0,i],i=>[n-1,i],i=>[i,0],i=>[i,n-1]],SI=[];
 sides.forEach((f,si)=>{for(let i=0;i<n;i++){const[r,c]=f(i),y=h(r,c);put(o+i*2,r,c,y);put(o+i*2+1,r,c,y-drop)}SI.push(o);o+=n*2});
 const mat=terrainMaterial(img,mask,s,l);
 const G=new THREE.Group();G.position.set(x,0,z);G.userData.q=[];
 for(let qi=0;qi<4;qi++){const r0=qi>>1?m:0,c0=qi&1?m:0,I=[];
  for(let r=r0;r<r0+m;r++)for(let c=c0;c<c0+m;c++){const a=r*n+c,b=a+1,cc=a+n,dd=cc+1;I.push(a,cc,b,b,cc,dd)}
  const S=(si,i0)=>{for(let i=i0;i<i0+m;i++){const a=SI[si]+i*2;I.push(a,a+1,a+2,a+2,a+1,a+3,a,a+2,a+1,a+2,a+3,a+1)}};
  S(qi>>1?1:0,c0);S(qi&1?3:2,r0);
  const ge=new THREE.BufferGeometry();ge.setAttribute('position',pos);ge.setAttribute('normal',nor);ge.setIndex(new THREE.BufferAttribute(new Uint32Array(I),1));
  ge.boundingBox=new THREE.Box3(new THREE.Vector3(c0*st,lo-drop,r0*st),new THREE.Vector3((c0+m)*st,hi,(r0+m)*st));ge.boundingSphere=ge.boundingBox.getBoundingSphere(new THREE.Sphere());
  const me=new THREE.Mesh(ge,mat);me.castShadow=me.receiveShadow=true;me.customDepthMaterial=TD;me.userData.terrain=1;G.add(me);G.userData.q.push(me)}
 G.userData.h=(px,pz)=>{const c=Math.min(Math.max((px-x)/st,0),n-1.001),r=Math.min(Math.max((pz-z)/st,0),n-1.001),j=c|0,i=r|0,u=c-j,v=r-i,a=h(i,j),b=h(i,j+1),cc=h(i+1,j),dd=h(i+1,j+1);return u+v<=1?a+(b-a)*u+(cc-a)*v:dd+(cc-dd)*(1-u)+(b-dd)*(1-v)};
 return G}
async function tex(b,srgb){const i=await bitmap(b),t=new THREE.Texture(i);t.flipY=false;t.colorSpace=srgb?THREE.SRGBColorSpace:THREE.NoColorSpace;t.anisotropy=8;t.generateMipmaps=true;t.minFilter=THREE.LinearMipmapLinearFilter;t.needsUpdate=true;return t}
async function getT(l,x,y){const k=tid(l,x,y),d=await load('T_'+k);const[i,m]=await Promise.all([tex(d.b.img,1),tex(d.b.mask,0)]);const g=terrainMesh(d,i,m);g.userData.img=i;g.visible=false;root.add(g);return g}
const cleared=new Map(); // tile key -> Set of building numbers a block has cleared
function visibleIdx(k,d){const D=new Set(cleared.get(k)||[]);if(hero?.ready)for(const b of M.hero?.replaces?.[k]||[])D.add(b);const idx=d.a.i,t=d.a.t0;if(!D.size)return idx;const o=[];for(let b=0;b<t.length;b++){if(D.has(b))continue;const e=b+1<t.length?t[b+1]:idx.length;for(let i=t[b];i<e;i++)o.push(idx[i])}return new Uint32Array(o)}
function refreshB(k){const m=tiles.get('B_'+k)?.v;if(m){m.geometry.setIndex(new THREE.BufferAttribute(visibleIdx(k,m.userData.b),1));state.dirty=true}}
function setCleared(list){const old=[...cleared.keys()];cleared.clear();for(const[k,b]of list){if(!cleared.has(k))cleared.set(k,new Set());cleared.get(k).add(b)}for(const k of new Set([...old,...cleared.keys()]))refreshB(k)}
async function getB(k,img){const d=await load('B_'+k),g=new THREE.BufferGeometry(),A=d.a;let idx=A.i;
 idx=visibleIdx(k,d);
 g.setAttribute('position',new THREE.BufferAttribute(A.p,4));g.setAttribute('uv',new THREE.BufferAttribute(A.uv,2));g.setAttribute('kind',new THREE.BufferAttribute(A.c,4));g.setIndex(new THREE.BufferAttribute(idx,1));g.computeVertexNormals();
 const m=new THREE.Mesh(g,buildingMaterial(img));m.position.set(d.meta.x,d.meta.zb,d.meta.z);m.scale.set(1/8,1/32,1/8);m.castShadow=m.receiveShadow=true;g.computeBoundingSphere();m.userData.b=d;m.userData.key=k;root.add(m);return m}
function want(k,fn){let t=tiles.get(k);if(t)return t;if(inflight.size>=(LOW?4:8))return null;t={v:null,used:0};tiles.set(k,t);inflight.add(k);fn().then(v=>{t.v=v;state.dirty=true},e=>{t.err=String(e);console.warn(k,String(e))}).finally(()=>inflight.delete(k));return t}
const cp=new THREE.Vector3(),near=(x,y,s)=>{const X=x-E0,Z=N0-y;return Math.hypot(Math.max(X-cp.x,0,cp.x-X-s),Math.max(cp.y-250,0),Math.max(Z-s-cp.z,0,cp.z-Z))};
let need=0,frameNo=0;const frus=new THREE.Frustum(),pv=new THREE.Matrix4(),bx=new THREE.Box3();
const seen=(x,y,s)=>{const X=x-E0,Z=N0-y;bx.min.set(X,-50,Z-s);bx.max.set(X+s,700,Z);return frus.intersectsBox(bx)};
function lod(){frameNo++;sortTrees();cp.copy(cam.position);need=0;const R1=state.r1??(LOW?2600:6500),R2=state.r2??(LOW?450:1500);frus.setFromProjectionMatrix(pv.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse),cam.coordinateSystem,RZ);
 const J=[];for(const[x,y]of M.L0)J.push([near(x,y,8000),x,y]);J.sort((a,b)=>a[0]-b[0]);
 for(const[d,x,y]of J){if(d>3000&&!tiles.has('T_'+tid(0,x,y))&&!seen(x,y,8000))continue;const t=want('T_'+tid(0,x,y),()=>getT(0,x,y));if(!t?.v){if(!t?.err)need++;continue}t.used=frameNo;t.v.visible=true;
  for(let qi=0;qi<4;qi++){const cx=x+(qi&1)*4000,cy=y+(qi>>1?0:4000),k=tid(1,cx,cy);let ok=false;
   if(M.L1.has(k)&&near(cx,cy,4000)<R1){const c=want('T_'+k,()=>getT(1,cx,cy));if(c?.v){c.used=frameNo;ok=true;c.v.visible=true;
     let first=false;if(M.B.has(k)&&state.buildings){const b=want('B_'+k,()=>getB(k,c.v.userData.img));if(b?.v){b.used=frameNo;b.v.visible=true}else if(!b?.err){need++;first=true}}
     for(let r=0;r<4;r++){const ex=cx+(r&1)*2000,ey=cy+(r>>1?0:2000),kk=tid(2,ex,ey);let o2=false;if(M.L2.has(kk)&&near(ex,ey,2000)<R2){const e=first&&!tiles.has('T_'+kk)?null:want('T_'+kk,()=>getT(2,ex,ey));if(e?.v){e.used=frameNo;o2=true;e.v.visible=true}else if(!e?.err)need++}c.v.userData.q[r].visible=!o2}}
    else if(!c?.err)need++}
   t.v.userData.q[qi].visible=!ok}}
 let live=0;for(const[k,t]of tiles){if(t.v&&t.used!==frameNo){if(t.v.visible){t.v.visible=false;state.dirty=true}if(k[2]!=='L'||k[3]!=='0')live++}}
 if(live>(LOW?16:32))for(const[k,t]of tiles)if(t.v&&t.used<frameNo-600&&!k.startsWith('T_L0')){t.v.traverse?.(o=>{o.geometry?.dispose();o.material?.map?.dispose();o.material?.userData?.mask?.dispose();o.material?.dispose?.()});root.remove(t.v);tiles.delete(k)}
}
const ray=new THREE.Raycaster();
function groundAt(x,z){if(hero?.h){const v=hero.h(x,z);if(v!=null)return v}const[E,N]=toUtm(x,z);for(const l of[2,1,0]){const s=SZ[l],bx=l<2?424000:424000,by=4472000,X=bx+Math.floor((E-bx)/s)*s,Y=by+Math.floor((N-by)/s)*s,t=tiles.get('T_'+tid(l,X,Y));if(t?.v)return t.v.userData.h(x,z)}return null}
// ---- bridges, one light mesh for both counties
async function loadBridges(){if(!M.bridges)return;const d=await load('BR'),g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(d.a.p,3));g.setAttribute('col',new THREE.BufferAttribute(d.a.c,4));g.setIndex(new THREE.BufferAttribute(d.a.i,1));g.computeVertexNormals();const m=new THREE.Mesh(g,bridgeMaterial());m.castShadow=m.receiveShadow=true;m.name='bridges';scene.add(m);decks=[d.a.p,d.a.i];state.dirty=true}
// bridge decks overhead near a spot: returns a test for "is there a deck above this point"
let decks=null;function under(x,z,R=130){if(!decks)return()=>false;const[p,I]=decks,g=(groundAt(x,z)??100)+2.5,L=[];for(let i=0;i<I.length;i+=3){const a=I[i]*3,b=I[i+1]*3,c=I[i+2]*3;if(Math.abs(p[a]-x)>R||Math.abs(p[a+2]-z)>R||Math.min(p[a+1],p[b+1],p[c+1])<g)continue;L.push([Math.min(p[a],p[b],p[c])-3,Math.max(p[a],p[b],p[c])+3,Math.min(p[a+2],p[b+2],p[c+2])-3,Math.max(p[a+2],p[b+2],p[c+2])+3])}return(X,Z)=>L.some(q=>X>q[0]&&X<q[1]&&Z>q[2]&&Z<q[3])}
function crownGeo(det){const c=new THREE.IcosahedronGeometry(1,det),p=c.attributes.position,V=new THREE.Vector3(),k=v=>1+.17*Math.sin(v.x*5.1+v.y*3.3)*Math.cos(v.z*4.7-v.y*2.1)+.09*Math.sin(v.x*11+v.z*9.)+(det>2?.10*Math.sin(v.x*17+v.y*13)*Math.sin(v.z*19-v.y*7)+.06*Math.sin(v.y*29+v.x*23)*Math.cos(v.z*27):0);
 for(let i=0;i<p.count;i++){V.fromBufferAttribute(p,i);const m=k(V);p.setXYZ(i,V.x*m,.6+V.y*Math.min(m,1.)*.4,V.z*m)}
 const tr=new THREE.CylinderGeometry(.03,.07,.8,6,1,true).toNonIndexed();tr.translate(0,.3,0);const g=new THREE.BufferGeometry(),P=new Float32Array(p.array.length+tr.attributes.position.array.length);P.set(p.array);P.set(tr.attributes.position.array,p.array.length);g.setAttribute('position',new THREE.BufferAttribute(P,3));g.computeVertexNormals();
 const N=g.attributes.normal,w=det>2?.55:1;for(let i=0;i<p.count;i++){V.set(p.getX(i),(p.getY(i)-.6)*2.2,p.getZ(i)).normalize();V.multiplyScalar(w).add(new THREE.Vector3(N.getX(i),N.getY(i),N.getZ(i)).multiplyScalar(1-w)).normalize();N.setXYZ(i,V.x,V.y,V.z)}return g}
// Crowns within 520 m of the camera use the fine shape, the rest a light one. One set of trees per city; far sets are hidden.
let trees=null;const NEAR=520,CAP=5000,FAR=9000;
async function loadTrees(){if(!M.trees?.length)return;const mat=treeMaterial(),mk=(g,c)=>{const m=new THREE.InstancedMesh(g,mat,c);m.castShadow=m.receiveShadow=true;m.name='trees';scene.add(m);return m},lg=crownGeo(1);
 const o=new THREE.Matrix4(),r_=new THREE.Quaternion(),up=new THREE.Vector3(0,1,0),p=new THREE.Vector3(),k=new THREE.Vector3();trees={sets:[],hi:mk(crownGeo(6),CAP),at:null};trees.hi.frustumCulled=false;trees.hi.count=0;
 const add=(T,x,z,r,geo)=>{const n=T.length/5,A=new Float32Array(n*16);for(let i=0;i<n;i++){const x=T[i*5],z=T[i*5+2];r_.setFromAxisAngle(up,(x*1.7+z)%6.28);o.compose(p.set(x,T[i*5+1],z),r_,k.set(T[i*5+4],T[i*5+3],T[i*5+4]));o.toArray(A,i*16)}
  const c=new THREE.Vector3(x,120,z),R=r*1.5,lo=mk(geo,n);lo.instanceMatrix.array.set(A);lo.instanceMatrix.needsUpdate=true;lo.visible=state.trees;let y=0;for(let i=0;i<n;i++)y+=T[i*5+1]/n;lo.boundingSphere=new THREE.Sphere(new THREE.Vector3(x,r<600?y:120,z),r<600?R+120:R+200);const s={T,n,A,lo,c,R,mixed:false};trees.sets.push(s);return s};
 const small=crownGeo(0);trees.groves=initGroves({THREE,cam,ctl,groundAt,state,LOW,E0,N0,flying:()=>!!fl,sets:trees.sets,changed:()=>sortTrees(true),make:(T,x,z,r)=>add(T,x,z,r,small)});
 for(const name of M.trees){const d=await load(name);add(d.a.t,d.meta.cx,d.meta.cz,d.meta.r,lg);sortTrees(true)}trees.ready=true}
function sortTrees(force){const t=trees;if(!t||(!force&&t.at&&t.at.distanceTo(cam.position)<60))return;const c=cam.position;t.at=c.clone();let a=0;
 for(const s of t.sets){const D=c.distanceTo(s.c);s.lo.visible=D<s.R+FAR;const close=D<s.R+NEAR;if(!close&&!s.mixed)continue;let b=0;
  for(let i=0;i<s.n;i++){const q=close&&a<CAP&&Math.hypot(s.T[i*5]-c.x,s.T[i*5+1]-c.y,s.T[i*5+2]-c.z)<NEAR,m=q?t.hi:s.lo,j=q?a++:b++;m.instanceMatrix.array.set(s.A.subarray(i*16,i*16+16),j*16)}s.lo.count=b;s.mixed=close;s.lo.instanceMatrix.needsUpdate=true}
 t.hi.count=a;t.hi.instanceMatrix.needsUpdate=true;state.dirty=true}
// ---- hero block
let hero=null;// metres from the edge of the detailed downtown, which is also how a phone decides it is worth the extra download
const heroFar=(x,z,y=0)=>{if(!M.hero||q.get('hero')==='0')return 1/0;const[a,b,c,d]=M.hero.rect;return Math.hypot(Math.max(a-x,0,x-c),Math.max(b-z,0,z-d),y)},heroNear=()=>heroFar(cam.position.x,cam.position.z,cam.position.y-110),heroSoon=(x,z)=>!!heroP&&!hero?.ready&&heroFar(x,z)<150;
let heroP=null;const wantHero=()=>heroP??=loadHero().catch(e=>{console.warn('downtown',e);heroP=null;hero=null});
async function loadHero(){if(!M.hero||q.get('hero')==='0')return;const hero_={};const g=new THREE.Group();g.name='hero';const mats=await heroMaterials(M.hero,load,tex);
 for(const nm of M.hero.meshes){const d=await load(nm);for(const p of d.meta.parts){const ge=new THREE.BufferGeometry();for(const[a,k,sz,norm]of p.attrs)ge.setAttribute(a,new THREE.BufferAttribute(d.a[k],sz,!!norm));if(p.index)ge.setIndex(new THREE.BufferAttribute(d.a[p.index],1));if(!ge.attributes.normal)ge.computeVertexNormals();
   const mt=mats[p.mat];if(!mt){console.warn('no material',p.mat);continue}let me;
   if(p.inst){const T=d.a[p.inst],n=T.length/16;me=new THREE.InstancedMesh(ge,mt,n);me.instanceMatrix.array.set(T);if(p.instColor){me.instanceColor=new THREE.InstancedBufferAttribute(d.a[p.instColor],3)}me.computeBoundingSphere()}else me=new THREE.Mesh(ge,mt);
   me.castShadow=p.cast!==0;me.receiveShadow=true;me.name=p.name||p.mat;me.userData.layer=p.layer||'';if(d.meta.info){const I=d.meta.info;me.userData.info=f=>{let lo=0,hi=I.length-1;while(lo<hi){const m=(lo+hi+1)>>1;if(I[m][0]<=f)lo=m;else hi=m-1}const b=I[lo];return{name:b[2],m:b[3],photo:b[4]==='photo'}}}g.add(me)}
  if(d.a.gh){const{gx,gz,gn,gm,gs}=d.meta.grid,h=d.a.gh;if(d.a.wk){const w=d.meta.walk;hero_.wk=(x,z)=>{const c=Math.floor((x-w.x)/w.s),r=Math.floor((z-w.z)/w.s);return c<0||r<0||c>=w.n||r>=w.m?2:d.a.wk[r*w.n+c]}}hero_.h=(x,z)=>{const c=(x-gx)/gs,r=(z-gz)/gs;if(c<0||r<0||c>=gn-1||r>=gm-1)return null;const j=c|0,i=r|0,u=c-j,v=r-i;return h[i*gn+j]*(1-u)*(1-v)+h[i*gn+j+1]*u*(1-v)+h[(i+1)*gn+j]*(1-u)*v+h[(i+1)*gn+j+1]*u*v}}}
 g.position.set(0,0,0);scene.add(g);hero_.g=g;U.heroRect.value.set(...M.hero.rect);hero=hero_;hero.ready=true;for(const k in M.hero.replaces||{})refreshB(k);state.dirty=true}
// ---- progressive renderer: every idle frame adds one sun sample, one sky sample and one sub-pixel offset
const FT={type:THREE.HalfFloatType,colorSpace:THREE.NoColorSpace,depthBuffer:true};let rtS,rtA,rtB,W=1,H=1,n=0;
const quadCam=new THREE.OrthographicCamera(-1,1,1,-1,0,1),quadG=new THREE.PlaneGeometry(2,2);
const vs='varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}';
const addM=new THREE.ShaderMaterial({uniforms:{a:{value:null},b:{value:null},k:{value:1}},vertexShader:vs,fragmentShader:'uniform sampler2D a,b;uniform float k;varying vec2 v;void main(){vec4 s=min(texture2D(b,v),vec4(40.));gl_FragColor=mix(texture2D(a,v),s,k);}',depthTest:false,depthWrite:false,toneMapped:false});
const outM=new THREE.ShaderMaterial({uniforms:{a:{value:null},ex:{value:1},vg:{value:.22}},vertexShader:vs,fragmentShader:`uniform sampler2D a;uniform float ex,vg;varying vec2 v;void main(){vec3 c=texture2D(a,v).rgb*ex;vec2 d=v-.5;c*=1.-vg*dot(d,d)*2.;float l=dot(c,vec3(.2126,.7152,.0722));c=max(mix(vec3(l),c,1.10),0.);gl_FragColor=vec4(c,1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 }`,depthTest:false,depthWrite:false});
const qm=new THREE.Mesh(quadG,addM),qs=new THREE.Scene();qm.frustumCulled=false;qs.add(qm);
function size(w,h){W=w;H=h;renderer.setSize(w,h);cam.aspect=w/h;const p=renderer.getPixelRatio();for(const r of[rtS,rtA,rtB])r?.dispose();const X=Math.round(w*p),Y=Math.round(h*p);rtS=new THREE.WebGLRenderTarget(X,Y,{...FT,samples:4});const F={type:HALF?THREE.HalfFloatType:THREE.FloatType,depthBuffer:false,minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter};rtA=new THREE.WebGLRenderTarget(X,Y,F);rtB=new THREE.WebGLRenderTarget(X,Y,F);state.dirty=true}
const halton=(i,b)=>{let f=1,r=0;while(i>0){f/=b;r+=f*(i%b);i=Math.floor(i/b)}return r},tv=new THREE.Vector3(),tc=new THREE.Color(),X1=new THREE.Vector3(),Y1=new THREE.Vector3();
function aim(l,dir,f,r){l.target.position.copy(f);l.position.copy(f).addScaledVector(dir,r*4);const c=l.shadow.camera;c.left=c.bottom=-r;c.right=c.top=r;c.near=r*.2;c.far=r*7;c.updateProjectionMatrix();l.shadow.bias=0;l.shadow.normalBias=Math.max(r/(LOW?1024:2048)*1.6,.02);l.target.updateMatrixWorld();l.updateMatrixWorld()}
function focus(){const f=tv.clone();const d=cam.position.distanceTo(ctl.target);let r=THREE.MathUtils.clamp(d*1.25,state.shadowR??170,42000);cam.getWorldDirection(X1);
 if(d<1500){X1.y=0;X1.normalize();f.copy(cam.position).addScaledVector(X1,Math.min(r*.75,d*1.2));f.y=ctl.target.y}else f.copy(ctl.target);return[f,r]}
let clock=0,sampTarget=q.has('spp')?+q.get('spp'):LOW?40:160;
function renderOnce(first){
 const alt=Math.max(cam.position.y-(groundAt(cam.position.x,cam.position.z)??100),1);cam.near=THREE.MathUtils.clamp(alt*.05,RZ?.08:.4,400);cam.far=RZ?160000:Math.max(30000,Math.min(160000,alt*300));U.fog.value=state.fog??THREE.MathUtils.lerp(.0000085,.000045,Math.exp(-alt/900));
 const acc=!first,i=n;if(acc)cam.setViewOffset(W,H,halton(i+1,2)-.5,halton(i+1,3)-.5,W,H);else cam.clearViewOffset();cam.updateProjectionMatrix();cam.updateMatrixWorld();
 const[f,r]=focus();const d=X1.copy(sunV);if(acc){const u=halton(i+1,5)*6.283,s=Math.sqrt(halton(i+1,7))*.0065;Y1.set(Math.cos(u),.2,Math.sin(u)).cross(sunV).normalize();d.addScaledVector(Y1,s).normalize()}
 aim(sun,d,f,r);
 if(acc){const z=halton(i+1,3)*.88+.12,p=halton(i+1,2)*6.28318,s=Math.sqrt(1-z*z);const w=new THREE.Vector3(Math.cos(p)*s,z,Math.sin(p)*s);skyRad(w,tc);sky.color.copy(tc);sky.intensity=2.55;sky.castShadow=true;sky.visible=true;aim(sky,w,f,r);hemi.intensity=.62;U.ao.value=0}
 else{sky.intensity=0;sky.visible=true;sky.castShadow=true;sky.shadow.needsUpdate=false;hemi.intensity=2.35;U.ao.value=1}
 skyRad(tv.set(0,.25,0),hemi.color);hemi.groundColor.set('#a89c86');scene.environmentIntensity=.55;
 dome.position.copy(cam.position);dome.scale.setScalar(120000);U.camAlt.value=alt;
 renderer.shadowMap.needsUpdate=true;renderer.setRenderTarget(rtS);renderer.clear();renderer.render(scene,cam);
 addM.uniforms.a.value=rtA.texture;addM.uniforms.b.value=rtS.texture;addM.uniforms.k.value=first?1:1/(n+1);qm.material=addM;renderer.setRenderTarget(rtB);renderer.render(qs,quadCam);[rtA,rtB]=[rtB,rtA];
 outM.uniforms.a.value=rtA.texture;outM.uniforms.ex.value=state.exposure??.94;qm.material=outM;renderer.setRenderTarget(null);renderer.render(qs,quadCam)}
const lastP=new THREE.Vector3(),lastQ=new THREE.Quaternion();let still=0,fps=0,lt=0;
function loop(t){requestAnimationFrame(loop);if(window.LVpause)return;step(t)}
let slow=0;function step(t){if(!q.has('dpr')&&!document.hidden&&lt&&n===0&&!need&&t-lt<400){slow=t-lt>60?slow+1:Math.max(slow-1,0);if(slow>40&&renderer.getPixelRatio()>.8){slow=0;renderer.setPixelRatio(Math.max(.8,renderer.getPixelRatio()*.75));size(innerWidth,innerHeight)}}fps=fps*.95+.05*1000/Math.max(t-lt,1);lt=t;land();fly(t);if(walk.on)walkStep(t);else ctl.update();const g=groundAt(cam.position.x,cam.position.z);if(g!=null&&!state.free&&!walk.on&&cam.position.y<g+1.5)cam.position.y=g+1.5;
 const moved=!lastP.equals(cam.position)||Math.abs(lastQ.dot(cam.quaternion))<1-1e-12;lastP.copy(cam.position);lastQ.copy(cam.quaternion);if(moved||need||t-clock>400){lod();if(!heroP){const d=heroNear();if(d<350||(!LOW&&!need&&d<3500))wantHero()}builder?.tick();ground();photo();trees?.groves?.();clock=t}
 names.draw();if(moved||state.dirty){state.dirty=false;still=0;n=0;renderer.info.reset();renderOnce(true);hud()}else if(++still>8&&n<sampTarget&&!need){renderOnce(false);n++;if(n%8==0||n==sampTarget)hud()}}
// ---- cameras
let fl=null;const ease=x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;
const calm=matchMedia('(prefers-reduced-motion: reduce)');
// A link can arrive before the ground it points at. Remember the height we guessed, and lift the camera once the real ground loads.
let pin=null;ctl.addEventListener('start',()=>{if(fl?.hold)return;pin=null;state.touched=performance.now()});
function land(){if(!pin||walk.on)return;const g=groundAt(pin.x,pin.z);if(g==null)return;const d=g-pin.g;if(Math.abs(d)>1.5){pin.g=g;if(fl){fl.b.y+=d;fl.d.y+=d}else{cam.position.y+=d;ctl.target.y+=d}state.dirty=true}}
function goto(c,ms=2600){pin=c.at?{x:c.at[0],z:c.at[1],g:c.at[2]}:null;if(calm.matches)ms=0;if(walk.on)walkOff(false);const p=new THREE.Vector3(...toScene(...c.pos)),t=new THREE.Vector3(...toScene(...c.target));if(c.sun&&!state.held){state.az=c.sun[0];state.alt=c.sun[1];setSun();sync()}state.exposure=c.exposure;state.shadowR=c.shadowR;state.fog=c.fog;state.cam=c.id;ctl.minDistance=.5;
 if(!ms){cam.position.copy(p);ctl.target.copy(t);cam.fov=c.fov;cam.lookAt(t);ctl.update();fl=null;state.dirty=true;c.done?.();return}
 fl={a:cam.position.clone(),b:p,c:ctl.target.clone(),d:t,f0:cam.fov,f1:c.fov,t0:performance.now(),ms,done:c.done,hold:c.hold}}
function fly(t){if(!fl)return;let k=Math.min((t-fl.t0)/fl.ms,1);const e=ease(Math.max(k,0)),D0=fl.a.distanceTo(fl.c),D1=fl.b.distanceTo(fl.d),L=Math.exp(Math.log(D0)*(1-e)+Math.log(D1)*e);const g=Math.abs(D1-D0)>50?(L-D0)/(D1-D0):e;ctl.target.lerpVectors(fl.c,fl.d,g);cam.position.lerpVectors(fl.a.clone().sub(fl.c).normalize(),fl.b.clone().sub(fl.d).normalize(),e).normalize().multiplyScalar(L).add(ctl.target);cam.fov=THREE.MathUtils.lerp(fl.f0,fl.f1,e);if(k>=1){cam.position.copy(fl.b);ctl.target.copy(fl.d);const done=fl.done;fl=null;done?.()}}
renderer.domElement.addEventListener('pointerdown',()=>{if(fl?.hold)return;fl=null;state.cam=null});
// ---- walking: eyes 1.65 m above the measured ground, walls and planters block, Escape or the button returns to the map
const EYE=1.65,walk={on:false,guide:false,yaw:0,pitch:0,keys:new Set(),t:0,s:0,pace:1.4,back:null},PATH=(M.walk||[]).map(p=>[p[0]-E0,N0-p[1]]),PL=[0];for(let i=1;i<PATH.length;i++)PL.push(PL[i-1]+Math.hypot(PATH[i][0]-PATH[i-1][0],PATH[i][1]-PATH[i-1][1]));
const pathAt=s=>{s=Math.min(Math.max(s,0),PL.at(-1));let i=1;while(i<PL.length-1&&PL[i]<s)i++;const k=(s-PL[i-1])/(PL[i]-PL[i-1]);return[PATH[i-1][0]+(PATH[i][0]-PATH[i-1][0])*k,PATH[i-1][1]+(PATH[i][1]-PATH[i-1][1])*k]};
let carAt=null;const cars=()=>{if(!hero?.ready)return[];if(!carAt){carAt=[];hero.g.traverse(m=>{if(m.isInstancedMesh&&m.userData.layer==='vehicles'){const a=m.instanceMatrix.array;for(let i=0;i<m.count;i++)carAt.push([a[i*16+12],a[i*16+14]])}})}return carAt};
const pieces=()=>builder.placed(),walls=initWalls({THREE,tiles,groundAt,pieces,trees:()=>trees,cars,allowed:(x,z)=>!inHero(x,z)||down_(x,z)});
const down_=(x,z)=>hero?.wk&&hero.wk(x,z)<2&&hero.wk(x+.3,z)<2&&hero.wk(x-.3,z)<2&&hero.wk(x,z+.3)<2&&hero.wk(x,z-.3)<2,inHero=(x,z)=>hero?.h?.(x,z)!=null;
const inMap=(x,z)=>x+E0>424600&&x+E0<495400&&N0-z>4472600&&N0-z<4535400;
// inside the hand-made downtown strip its own walking map decides; everywhere else building walls do. The strip's outer edge is open.
const open=(x,z,x0=x,z0=z)=>inMap(x,z)&&(!inHero(x,z)||!inHero(x0,z0)||down_(x,z)||!down_(x0,z0))&&walls.clear(x0,z0,x,z);
function startWalk(x,z,yaw,pitch,town){
 walk.on=true;walk.town=!!town;walk.to=null;ctl.enabled=false;walk.s=0;cam.position.set(x,(groundAt(x,z)??cam.position.y-EYE)+EYE,z);walk.yaw=yaw;walk.pitch=pitch;cam.fov=62;state.shadowR=150;state.cam=null;if(!state.held){state.az=205;state.alt=42;setSun();sync()}walk.t=performance.now();guide(false);$('#wguide').hidden=$('#wpace').hidden=!town;$('#walk').hidden=false;$('#info').hidden=true;document.body.classList.add('walking');$('#wexit').focus({preventScroll:true});aimWalk();state.dirty=true;names.ensure(x,z)}
const keepBack=()=>{walk.back={p:cam.position.clone(),t:ctl.target.clone(),f:cam.fov,r:state.shadowR};if(cam.position.y-(groundAt(cam.position.x,cam.position.z)??0)<4)walk.back=null};
function walkOn(){if(!hero?.ready||!PATH.length)return;fl=null;keepBack();const[x,z]=pathAt(0),[X,Z]=pathAt(9);startWalk(x,z,Math.atan2(X-x,-(Z-z)),.06,true)}
// Walk anywhere: fly down, wait for the street to load, then step onto open ground near the spot.
let trip=0;async function walkAt(x,z,look,on,after){if(walk.on)walkOff(false);const id=++trip;await names.ensure(x,z);if(id!==trip)return;const lane=on?names.along(on,x,z):names.nearest(x,z,9);if(on&&lane){x=lane.x;z=lane.z;
  // where the street runs over a bridge, start further along it, on the ground
  const deck=under(x,z,700);if(deck(x,z))out:for(let r=50;r<=600;r+=50)for(let k=0;k<16;k++){const q=names.along(on,x+Math.cos(k*.3927)*r,z+Math.sin(k*.3927)*r);if(q&&Math.hypot(q.x-x,q.z-z)<700&&!deck(q.x,q.z)){x=q.x;z=q.z;break out}}}const g=groundAt(x,z)??100;keepBack();const back=walk.back,v=cam.position.clone().sub(ctl.target).setY(0);if(v.lengthSq()<1)v.set(0,0,1);v.normalize().multiplyScalar(look?26:40);
 $('#toast').textContent=T('Walking down to the street');$('#toast').hidden=false;
 goto({pos:[x+v.x+E0,N0-z-v.z,g+22],target:[x+E0,N0-z,g+2],fov:52,done(){const t0=performance.now();(function wait(){if(id!==trip)return;if(fl)return;if(need&&performance.now()-t0<9000||heroSoon(x,z)&&performance.now()-t0<30000)return setTimeout(wait,150);$('#toast').hidden=true;const[a,b]=look&&walls.stand(...look,x,z)||walls.free(x,z,under(x,z));walk.back=back;const yaw=look?Math.atan2(look[0]-a,-(look[1]-b)):walls.view(a,b,names.nearest(a,b,14)?.yaw);startWalk(a,b,yaw,look?.03:.04,false);walk.after=after})()}},1500)}
function walkOff(fly_=true){if(!walk.on)return;walk.on=false;walk.to=null;guide(false);walk.keys.clear();ctl.enabled=true;$('#walk').hidden=true;document.body.classList.remove('walking');const h=cam.position,b=walk.back;state.shadowR=b?.r;if(!fly_)return;
 const d=new THREE.Vector3(Math.sin(walk.yaw),0,-Math.cos(walk.yaw));fl={a:cam.position.clone(),b:b?b.p:h.clone().addScaledVector(d,-150).setY(h.y+120),c:ctl.target.clone(),d:b?b.t:h.clone().addScaledVector(d,20),f0:cam.fov,f1:b?b.f:40,t0:performance.now(),ms:1800,done:walk.after};walk.after=null;$('#walkhere').focus()}
function guide(v){walk.guide=v;$('#wguide').textContent=T(v?'Pause':'Guided walk');$('#wguide').setAttribute('aria-pressed',v)}
function aimWalk(){const c=Math.cos(walk.pitch);ctl.target.set(cam.position.x+Math.sin(walk.yaw)*c*20,cam.position.y+Math.sin(walk.pitch)*20,cam.position.z-Math.cos(walk.yaw)*c*20);cam.lookAt(ctl.target)}
function walkStep(t){let f=(walk.keys.has('f')?1:0)-(walk.keys.has('b')?1:0);const dt=Math.min((t-walk.t)/1000,.1);walk.t=t;const K=walk.keys,r=(K.has('r')?1:0)-(K.has('l')?1:0),run=K.has('run')?2.6:1;
 if(K.has('tl')||K.has('tr'))walk.yaw+=(K.has('tr')?1:-1)*dt*1.3;let x=cam.position.x,z=cam.position.z;const step_=(dx,dz)=>{const go=(a,b)=>{if(!open(x+a,z+b,x,z))return false;x+=a;z+=b;return true};return go(dx,dz)||Math.abs(dx)>.004&&go(dx,0)||Math.abs(dz)>.004&&go(0,dz)};
 if(f||r){if(walk.guide)guide(false);const v=2.*run*dt/Math.hypot(f,r),s=Math.sin(walk.yaw),c=Math.cos(walk.yaw),dx=(s*f+c*r)*v,dz=(-c*f+s*r)*v;step_(dx,dz);walk.to=null}
 else if(walk.to){const ax=walk.to[0]-x,az=walk.to[1]-z,d=Math.hypot(ax,az),m=Math.min(d,dt*Math.min(9,2.4+d*.12));if(d<.4||!step_(ax/d*m,az/d*m))walk.to=null}
 else if(walk.guide){walk.s+=walk.pace*dt;if(walk.s>=PL.at(-1)){walk.s=PL.at(-1);guide(false)}const[a,b]=pathAt(walk.s),[c,d]=pathAt(walk.s+7);x=a;z=b;if(!walk.look){const y=Math.atan2(c-a,-(d-b));let q=y-walk.yaw;q=Math.atan2(Math.sin(q),Math.cos(q));walk.yaw+=q*Math.min(dt*1.4,1);walk.pitch+=(.07-walk.pitch)*Math.min(dt,1)}}
 const g=groundAt(x,z);const y=(g??cam.position.y-EYE)+EYE;if(x!==cam.position.x||z!==cam.position.z||Math.abs(y-cam.position.y)>.01){cam.position.x=x;cam.position.z=z;cam.position.y+=(y-cam.position.y)*Math.min(dt*10,1)}aimWalk()}
const KEY={KeyW:'f',ArrowUp:'f',KeyS:'b',ArrowDown:'b',KeyA:'l',KeyD:'r',ArrowLeft:'tl',ArrowRight:'tr',ShiftLeft:'run',ShiftRight:'run'};
addEventListener('keydown',e=>{if(!walk.on)return;if(e.code==='Escape'){walkOff();return}const k=KEY[e.code];if(k){walk.keys.add(k);e.preventDefault()}});addEventListener('keyup',e=>walk.keys.delete(KEY[e.code]));addEventListener('blur',()=>walk.keys.clear());
{const el=renderer.domElement;let p=null;el.addEventListener('pointerdown',e=>{if(walk.on){p=[e.clientX,e.clientY];walk.look=true;el.setPointerCapture(e.pointerId)}});el.addEventListener('pointermove',e=>{if(!p||!walk.on)return;const k=.0032*cam.fov/60;walk.yaw-=(e.clientX-p[0])*k;walk.pitch=THREE.MathUtils.clamp(walk.pitch+(e.clientY-p[1])*k,-1.2,1.35);p=[e.clientX,e.clientY]});for(const n of['pointerup','pointercancel'])el.addEventListener(n,()=>{p=null;walk.look=false});
 el.addEventListener('wheel',e=>{if(!walk.on)return;e.preventDefault();cam.fov=THREE.MathUtils.clamp(cam.fov+e.deltaY*.02,25,75);state.dirty=true},{passive:false})}
// ---- picking and HUD
const SRC=['','Height measured from the air in 2019','Height measured from the air in 2019','Height from OpenStreetMap','Height worked out from the number of floors','Height is our best guess','Height measured from the air in 2024'];
let down=null;renderer.domElement.addEventListener('pointerdown',e=>down=[e.clientX,e.clientY]);
renderer.domElement.addEventListener('pointerup',e=>{const d=down;down=null;if(!d||Math.hypot(e.clientX-d[0],e.clientY-d[1])>(e.pointerType==='touch'?10:4))return;if(walk.on){const h=hitAt(e.clientX,e.clientY);if(h&&h.distance<140){guide(false);walk.to=[h.point.x,h.point.z]}return}if(builder?.tap(e.clientX,e.clientY))return;const nm=names.hit(e.clientX,e.clientY);if(nm)return showSpot({x:nm.x,z:nm.z,title:nm.name});pick(e.clientX,e.clientY)});
function hitAt(px,py){cam.clearViewOffset();cam.updateProjectionMatrix();cam.updateMatrixWorld();ray.setFromCamera(new THREE.Vector2(px/W*2-1,1-py/H*2),cam);const o=[];scene.traverseVisible(m=>{if(m.isMesh&&m!==dome&&m.name!=='bridges'&&!m.isInstancedMesh&&!m.userData.piece&&!m.userData.skip)o.push(m)});return ray.intersectObjects(o,false)[0]}
// is there a clear line between two points? used to pick a camera angle that no building hides
function clearLine(a,b){const v=b.clone().sub(a),d=v.length();ray.set(a,v.normalize());ray.far=d;const o=[];scene.traverseVisible(m=>{if(m.isMesh&&m!==dome&&m.name!=='bridges'&&!m.isInstancedMesh&&!m.userData.piece&&!m.userData.skip&&!m.userData.terrain)o.push(m)});const h=ray.intersectObjects(o,false).length;ray.far=Infinity;return!h}
function buildingAt(h){const d=h?.object.userData;if(!d?.b)return null;const A=d.b.a,idx=h.object.geometry.index.array[h.faceIndex*3],full=A.i;let lo=0,hi=A.t0.length-1;while(lo<hi){const m=(lo+hi+1)>>1;if(full[A.t0[m]]<=idx)lo=m;else hi=m-1}return[d.key,lo]}
// ---- the card for a spot: what it is, and what you can do there
let spotAt=null;const spotLink=()=>`${location.origin}${HOME}#p=${Math.round(spotAt.x+E0)},${Math.round(N0-spotAt.z)}`;
function pick(px,py){const h=hitAt(px,py);if(!h){$('#info').hidden=true;return}const d=h.object.userData,q={x:h.point.x,z:h.point.z,y:h.point.y},b=buildingAt(h);
 if(b){const D=d.b,k=b[1];q.title=D.meta.names[k];q.kind='Building';q.lines=[T('{0} feet tall',Math.round(D.a.h[k]/30.48)),T(SRC[D.a.s[k]]),T('Windows, doors and colors are drawn, not real')];q.wall=h.face.normal}
 else if(d.info){const i=d.info(h.faceIndex);q.title=i.name;q.kind='Building';q.lines=[T('{0} feet tall',Math.round(i.m*3.2808)),T(SRC[6]),T(i.photo?'Front modelled from dated photos':'Front is our best guess')]}
 showSpot(q)}
async function showSpot(q){spotAt=q;if(innerWidth<760){$('#nav').hidden=true;$('#viewbtn').setAttribute('aria-expanded',false)}await Promise.all([names.places(),names.ensure(q.x,q.z,150)]);if(spotAt!==q)return;const st=names.street(q.x,q.z),near=names.closest(q.x,q.z,q.kind?60:140),[la,lo]=utmToLL(q.x+E0,N0-q.z);
 $('#ititle').textContent=q.title||(q.kind?T('Building'):near?.[0])||st||T('This spot');const L=[...(q.lines||[])];if(st&&st!==$('#ititle').textContent)L.unshift(T('Near {0}',st));else if(near&&near[0]!==$('#ititle').textContent)L.unshift(T('Near {0}',near[0]));
 $('#ilines').replaceChildren(...L.map(t=>Object.assign(document.createElement('li'),{textContent:t})));$('#icoord').textContent=`${la.toFixed(5)}, ${lo.toFixed(5)}`;
 const f=new URL(`https://github.com/${window.LV_REPO}/issues/new`);f.searchParams.set('template','fix.yml');f.searchParams.set('title',`Fix: ${$('#ititle').textContent}`);f.searchParams.set('where',`${$('#ititle').textContent}, ${la.toFixed(5)}, ${lo.toFixed(5)}`);$('#ifix').href=f;$('#icopy').textContent=T('Copy link');$('#info').hidden=false}
function flyTo(x,z,d=300,done){const g=groundAt(x,z)??110;goto({pos:[x+E0-d*.45,N0-z-d*.9,g+d*.62],target:[x+E0,N0-z,g],at:[x,z,g],fov:42,sun:[208,44],done},2200)}
$('#iclose').onclick=()=>{$('#info').hidden=true};
$('#iwalk').onclick=()=>{let{x,z,wall:w,on}=spotAt;if(w){x+=w.x*3;z+=w.z*3}$('#info').hidden=true;walkAt(x,z,null,on)};
$('#ibuild').onclick=()=>{const{x,z}=spotAt;builder.openAt(x,z)};
$('#icopy').onclick=async()=>{const l=spotLink();try{await navigator.clipboard.writeText(l)}catch{const i=document.createElement('input');i.value=l;$('#info').append(i);i.select();document.execCommand('copy');i.remove()}$('#icopy').textContent=T('Copied')};
// links to a spot: #p=easting,northing
function fromSpot(){const m=/^#p=(\d{6}),(\d{7})\b/.exec(location.hash);if(!location.hash.startsWith('#p='))return;const x=m?+m[1]-E0:NaN,z=m?N0-m[2]:NaN;if(!inMap(x,z)){$('#toast').textContent=T('That link doesn\'t lead to a place on this map.');$('#toast').hidden=false;setTimeout(()=>$('#toast').hidden=true,5000);return}if(walk.on)walkOff(false);if(builder.on)builder.open(false);flyTo(x,z,260);dispatchEvent(new Event('lv-began'));showSpot({x,z})}
addEventListener('hashchange',fromSpot);
function hud(){const[E,N]=toUtm(ctl.target.x,ctl.target.z),[la,lo]=utmToLL(E,N);$('#pos').textContent=`${la.toFixed(5)}, ${lo.toFixed(5)}`;$('#ref').textContent=need?T('Loading'):n<sampTarget?T('Sharpening {0}%',Math.round(n/sampTarget*100)):T('Sharp');$('#north').style.transform=`rotate(${-ctl.getAzimuthalAngle()*-180/Math.PI}deg)`;if(walk.on){const st=names.street(cam.position.x,cam.position.z,110,$('#wstreet').textContent);$('#wstreet').textContent=st||T('Lehigh Valley')}}
function sync(){$('#az').value=state.az;$('#alt').value=state.alt}
for(const c of CAMERAS.filter(c=>!c.qa)){const b=document.createElement('button');b.textContent=T(c.label);b.onclick=()=>goto(c);$('#cams').append(b)}
const DAY={morning:[105,16,0],midday:[185,60,0],evening:[262,13,0],night:[150,42,1]};
function day(k){const d=DAY[k];state.held=!!d;state.night=d?.[2]??0;if(d){state.az=d[0];state.alt=d[1]}setSun();sync();document.querySelectorAll('[data-day]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.day===k))}
for(const b of document.querySelectorAll('[data-day]'))b.onclick=()=>day(b.dataset.day);
for(const[i,k]of[['#az','az'],['#alt','alt']])$(i).oninput=e=>{const v=+e.target.value;if(state.night)day('');state[k]=v;state.held=true;setSun()};
$('#namesOn').onchange=e=>{names.on=e.target.checked};
for(const b of document.querySelectorAll('[data-kind]'))b.onclick=()=>{const k=names.only===b.dataset.kind?'':b.dataset.kind;names.only=k;document.querySelectorAll('[data-kind]').forEach(q=>q.setAttribute('aria-pressed',q.dataset.kind===k));if(k&&cam.position.y-(groundAt(ctl.target.x,ctl.target.z)??100)<900){const t=ctl.target;flyTo(t.x,t.z,innerWidth<760?4600:2400)}if(innerWidth<760&&k)$('#viewbtn').click()};
for(const b of document.querySelectorAll('[data-style]'))b.onclick=()=>style(b.dataset.style);
function style(s){state.style=s;U.style.value={photo:0,model:1,evidence:2}[s];document.querySelectorAll('[data-style]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.style===s));$('#legend').hidden=s!=='evidence';state.dirty=true}
$('#walkgo').onclick=async()=>{const b=$('#walkgo'),t=b.textContent;b.disabled=true;b.textContent=T('Loading downtown');await wantHero();b.disabled=false;b.textContent=t;$('#nav').hidden=true;$('#viewbtn').setAttribute('aria-expanded',false);if(!builder.on)walkOn()};$('#walkhere').onclick=()=>{const c=ctl.target,h=hitAt(innerWidth/2,innerHeight/2)?.point??c;dispatchEvent(new Event('lv-began'));$('#nav').hidden=true;$('#viewbtn').setAttribute('aria-expanded',false);walkAt(h.x,h.z)};$('#wexit').onclick=()=>walkOff();for(const[i,k]of[['#wleft','tl'],['#wright','tr']]){const b=$(i);b.onpointerdown=e=>{walk.keys.add(k);b.setPointerCapture(e.pointerId)};b.onpointerup=b.onpointercancel=()=>walk.keys.delete(k)}$('#wguide').onclick=()=>{if(!walk.guide){let b=1e9;for(let s=0;s<PL.at(-1);s+=1){const[x,z]=pathAt(s),d=Math.hypot(x-cam.position.x,z-cam.position.z);if(d<b){b=d;walk.s=s}}if(walk.s>PL.at(-1)-3)walk.s=0}guide(!walk.guide)};$('#wpace').onclick=()=>{walk.pace=walk.pace<2?4.2:walk.pace<5?8.4:1.4;$('#wpace').textContent=T(walk.pace<2?'Walking pace':walk.pace<5?'3x pace':'6x pace')};
for(const[id,k]of[['#wfwd','f'],['#wback','b']]){const b=$(id);b.onpointerdown=e=>{walk.keys.add(k);b.setPointerCapture(e.pointerId)};b.onpointerup=b.onpointercancel=()=>walk.keys.delete(k)}
// Enter, Space and screen readers send a click with no pointer: take one step or a small turn
for(const[id,f,y]of[['#wfwd',4,0],['#wback',-3,0],['#wleft',0,-.52],['#wright',0,.52]])$(id).onclick=e=>{if(e.detail||!walk.on)return;guide(false);walk.yaw+=y;if(f)walk.to=[cam.position.x+Math.sin(walk.yaw)*f,cam.position.z-Math.cos(walk.yaw)*f];state.dirty=true};
$('#roads').onchange=e=>{U.roads.value=e.target.checked?1:0;state.dirty=true};$('#bld').onchange=e=>{state.buildings=e.target.checked;lod();state.dirty=true};
// the map by keyboard: arrows move, Shift and arrows turn or tilt, plus and minus zoom
renderer.domElement.tabIndex=0;renderer.domElement.setAttribute('role','application');renderer.domElement.setAttribute('aria-label',T('3D map. Arrow keys move, Shift with arrow keys turns and tilts, plus and minus zoom.'));
renderer.domElement.addEventListener('keydown',e=>{if(walk.on||builder.picked||e.ctrlKey||e.metaKey||e.altKey)return;const k=e.key,v=cam.position.clone().sub(ctl.target),d=v.length(),a=ctl.getAzimuthalAngle();const x=k==='ArrowRight'?1:k==='ArrowLeft'?-1:0,z=k==='ArrowDown'?1:k==='ArrowUp'?-1:0;
 if(x||z){if(e.shiftKey){const s=new THREE.Spherical().setFromVector3(v);s.theta+=x*.12;s.phi=Math.min(1.5,Math.max(.05,s.phi+z*.08));cam.position.copy(ctl.target).add(v.setFromSpherical(s))}else{const m=new THREE.Vector3(x*Math.cos(a)+z*Math.sin(a),0,-x*Math.sin(a)+z*Math.cos(a)).multiplyScalar(d*.08);cam.position.add(m);ctl.target.add(m)}}
 else if('+=-_'.includes(k)){const f=k==='-'||k==='_'?1.2:1/1.2;if(d*f>ctl.maxDistance||d*f<8)return;cam.position.copy(ctl.target).add(v.multiplyScalar(f))}else return;
 e.preventDefault();fl=null;state.dirty=true});
$('#north').onclick=()=>{const d=cam.position.distanceTo(ctl.target),v=cam.position.clone().sub(ctl.target),h=Math.hypot(v.x,v.z);cam.position.set(ctl.target.x,cam.position.y,ctl.target.z+h);state.dirty=true};
$('#save').onclick=()=>{const a=document.createElement('a');a.download=`lehigh-valley-${state.cam||'view'}.png`;a.href=renderer.domElement.toDataURL('image/png');a.click()};
addEventListener('resize',()=>{if(!window.LVfixed)size(innerWidth,innerHeight)});
document.body.classList.toggle('clean',q.has('clean'));
size(innerWidth,innerHeight);setSun();style(q.get('style')||'photo');
if(M.season){U.leaf.value.fromArray(M.season.leaf);image('season.webp').then(w=>{const t=new THREE.Texture(w);t.flipY=false;t.needsUpdate=true;U.wood.value=t;U.season.value=$('#season').checked?1:0;state.dirty=true}).catch(()=>{})}$('#season').onchange=e=>{U.season.value=e.target.checked?1:0;state.dirty=true};
image('county.webp').then(w=>{const t=new THREE.Texture(w);t.flipY=false;t.needsUpdate=true;U.county.value=t;state.dirty=true}).catch(()=>{});
goto(CAMERAS.find(c=>c.id===q.get('cam'))||CAMERAS.find(c=>c.id==='evening'),0);loadTrees().catch(e=>console.warn('trees',e));setTimeout(function later(){if(need)return setTimeout(later,400);loadBridges().catch(e=>console.warn('bridges',e))},1200);
const names=initNames({THREE,cam,ctl,groundAt,walk,E0,N0,LOW});
const ground=initGround({THREE,names,cam,groundAt,state,U,LOW});const photo=initPhoto({THREE,cam,ctl,walk,groundAt,state,U,LOW,E0,N0,flying:()=>!!fl});
const builder=initBuilder({clearLine,flying:()=>!!fl,walls,names,walkAt,flyTo,THREE,scene,cam,ctl,state,renderer,groundAt,hitAt,buildingAt,setCleared,goto,setSun,toScene,toUtm,E0,N0,LOW,walk,walkOff,wantHero,settle:(x,z)=>hero?.ready||heroFar(x,z)>330?null:Promise.race([wantHero(),new Promise(r=>setTimeout(r,30000))]),isReady:()=>!need,render:k=>{renderOnce(true);for(let i=0;i<k;i++){n=i;renderOnce(false)}n=k}});
fromSpot();requestAnimationFrame(loop);
window.LV={builder,photo,under,hitAt,cars,names,walls,walkAt,day,flyTo,showSpot,get flying(){return !!fl},LOW,wantHero,walk,walkOn,walkOff,PATH,PL,pathAt,isOpen:(x,z)=>!!open(x,z),THREE,scene,cam,ctl,state,renderer,goto,CAMERAS,tiles,utmToLL,llToUtm,toUtm,toScene,setSun,size,style,U,groundAt,pick,get n(){return n},get need(){return need},get trees(){return trees},get hero(){return hero},get W(){return W},set spp(v){sampTarget=v},get spp(){return sampTarget},render(k){for(let i=0;i<k&&n<sampTarget;i++){renderOnce(false);n++}hud();return n}};
