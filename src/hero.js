import * as THREE from 'three';
import {U,patch} from './materials.js';
// One physically based material; the id in col.a picks the surface. All patterns are procedural and in metres, so no texture files or third-party art are needed.
export async function heroMaterials(info,load,tex){
 const g=await load('H_ground'),refl=await tex(g.b.refl,0);refl.anisotropy=16;
 const head=`varying vec4 vC;varying vec2 vU;varying float vE;uniform sampler2D tRefl;uniform vec4 uRect;uniform vec2 uAx;float gR,gM;vec3 gN;
 float ln(float x,float w){float f=abs(fract(x)-.5);float a=fwidth(x)*1.2;return 1.-smoothstep(w,w+a,.5-f);}
 vec3 lin(vec3 c){return pow(c,vec3(2.2));}
 `;
 const color=`{int id=int(vC.a+.5);vec3 c=lin(vC.rgb/255.);gR=.85;gM=0.;float d=distance(vW,cameraPosition),nr=1.-smoothstep(25.,140.,d);vec2 g=vec2(dot(vW.xz,uAx),dot(vW.xz,vec2(-uAx.y,uAx.x)));
  if(id==1){vec2 b=vec2(vU.x/.215,vU.y/.0775);b.x+=.5*step(.5,fract(b.y*.5));vec2 w=fwidth(b);float m=max(1.-smoothstep(.03,.03+w.x*1.2,min(fract(b.x),1.-fract(b.x))),1.-smoothstep(.07,.07+w.y*1.2,min(fract(b.y),1.-fract(b.y))));float k=h21(floor(b)+3.);float f=1.-smoothstep(.12,.42,max(w.x,w.y));c*=mix(1.,.72+.5*k,f*.75);c=mix(c,vec3(.30,.27,.24),m*f*.42);c*=.86+.28*fbm(vU*vec2(.22,.5)+vE);gR=.9;}
  else if(id==2){vec2 b=vU/vec2(3.,1.85);float j=max(ln(b.x,.0035),ln(b.y,.005));c*=.90+.18*fbm(vU*.7);c*=1.-.35*j*nr;gR=.82;}
  else if(id==10){vec2 b=vec2(vU.x/.9,vU.y/.42);b.x+=.5*step(.5,fract(b.y*.5));float j=max(ln(b.x,.006),ln(b.y,.012));c*=.86+.2*h21(floor(b))*nr+.12*fbm(vU*1.4);c*=1.-.32*j*nr;gR=.8;}
  else if(id==0){c*=.93+.12*fbm(vU*.8);gR=.7;}
  else if(id==3){vec3 N=normalize(cross(dFdx(vW),dFdy(vW)));vec3 V=normalize(vW-cameraPosition);if(dot(N,V)>0.)N=-N;vec3 T=normalize(vec3(N.z,0.,-N.x)+1e-5);
   vec3 R=vec3(3.4,3.7,5.);vec3 dr=vec3(dot(V,T),V.y,max(-dot(V,N),.02));float tx=vU.x;vec2 cell=floor(vec2(tx/R.x,vU.y/R.y));vec3 p=vec3(fract(tx/R.x)*R.x,fract(vU.y/R.y)*R.y,0.);
   vec3 t3=vec3((dr.x>0.?R.x-p.x:-p.x)/(abs(dr.x)<1e-4?1e-4:dr.x),(dr.y>0.?R.y-p.y:-p.y)/(abs(dr.y)<1e-4?1e-4:dr.y),R.z/dr.z);float k=h21(cell+17.),tt=min(t3.x,min(t3.y,t3.z));vec3 q=p+dr*tt;
   vec3 wl=mix(vec3(.42,.39,.34),vec3(.30,.32,.34),step(.5,fract(k*9.1)));vec3 rm=tt==t3.z?wl*(.55+.35*h21(floor(q.xy*vec2(1.2,.9))+cell)):tt==t3.y?(dr.y>0.?vec3(.55,.54,.50)+step(.82,fract(q.x*.6))*.9:vec3(.16,.13,.10)):wl*.6;rm*=mix(.95,.22,clamp(q.z/R.z,0.,1.));
   float bl=step(vC.r>120.?2.:.80,k)*step(fract(k*7.3)*.85,p.y/R.y);rm=mix(rm,vec3(.50,.48,.43),bl*.8);float near=1.-smoothstep(60.,220.,d);c=mix(vec3(.055,.065,.075),rm*mix(.42,1.15,smoothstep(.2,.55,vC.r/255.))+.012,near);gR=.05;gM=0.;}
  else if(id==4){vec2 t=(vW.xz-uRect.xy)/(uRect.zw-uRect.xy);float r=texture2D(tRefl,t).r;c=vec3(.057,.055,.052)*(.72+1.0*smoothstep(.16,.52,r));c=mix(c,vec3(.33,.32,.295),smoothstep(.43,.56,r)*.85);float n=vn(vW.xz*38.),n2=fbm(vW.xz*.55);c*=mix(1.,.72+.56*n,nr*.85);c*=.86+.3*n2;float cr=smoothstep(.009,.0,abs(fbm(vW.xz*.42+4.)-.47))*step(.52,vn(vW.xz*.09));c*=1.-.34*cr*nr;gR=.86;}
  else if(id==5){vec2 t=(vW.xz-uRect.xy)/(uRect.zw-uRect.xy);float r=texture2D(tRefl,t).r;vec3 cn=vec3(.40,.385,.35),br=vec3(.20,.105,.078),as=vec3(.075,.076,.078);float k=smoothstep(.34,.58,r);
   vec2 q=g/1.52;float j=max(ln(q.x,.004),ln(q.y,.004));cn*=.80+.14*h21(floor(q))+.30*fbm(vW.xz*.55)*(.6+.8*vn(vW.xz*4.));cn*=1.-.32*j*nr;cn*=mix(1.,.9+.2*vn(vW.xz*60.),nr);
   vec2 b=g/vec2(.205,.102);b.x+=.5*step(.5,fract(b.y*.5));float fb=1.-smoothstep(.25,.8,max(fwidth(b.x),fwidth(b.y)));br*=mix(1.,.72+.55*h21(floor(b)),fb);br*=1.-.45*fb*max(1.-smoothstep(.02,.08,min(fract(b.x),1.-fract(b.x))),1.-smoothstep(.04,.14,min(fract(b.y),1.-fract(b.y))));
   as*=.8+.4*vn(vW.xz*30.);c=mix(mix(as,cn*.72,smoothstep(.22,.40,r)),cn*(.82+.35*r),k);gR=.88;}
  else if(id==12){vec2 b=g/vec2(.205,.102);b.x+=.5*step(.5,fract(b.y*.5));float fb=1.-smoothstep(.25,.8,max(fwidth(b.x),fwidth(b.y)));c*=mix(1.,.72+.55*h21(floor(b)),fb);c*=1.-.45*fb*max(1.-smoothstep(.02,.08,min(fract(b.x),1.-fract(b.x))),1.-smoothstep(.04,.14,min(fract(b.y),1.-fract(b.y))));}
  else if(id==6){gR=.38;gM=.35;}
  else if(id==7){float n=fbm(vW.xz*3.1);c=mix(vec3(.07),c*.86,smoothstep(.12,.42,n+.12*vn(vW.xz*40.)));gR=.7;}
  else if(id==8){c*=.6+.8*fbm(vW.xz*4.);}
  else if(id==9){c*=.80+.32*fbm(vW.xz*.35)+.1*vn(vW.xz*3.);}
  else if(id==11){c*=.86+.22*vn(vW.xz*9.);c*=1.-.3*ln(g.x/1.8,.004)*nr;}
  else if(id==13){c*=.55+.9*h21(floor(vW.xz*2.3)+floor(vW.y*2.1));gR=.75;}
  else if(id==14){c*=.65+.6*vn(vec2(vU.x*22.,vU.y*4.));gR=.95;}
  else if(id==15){gR=.4;}
  if(id==1)c=mix(vec3(dot(c,vec3(.3,.59,.11))),c,.80);if(style>.5&&style<1.5){float l=dot(c,vec3(.3,.59,.11));c=id==3?vec3(.24,.26,.28):id==4?vec3(.42,.41,.40):id==13?vec3(.55,.58,.50):vec3(.74,.72,.68);gR=.9;gM=0.;}
  if(style>1.5){c=vE<4.5?vec3(.70,.33,.10):vE<5.5?vec3(.46,.07,.04):vE<6.5?vec3(.012,.075,.175):vec3(.42,.33,.02);gR=.9;gM=0.;}
  diffuseColor.rgb=c;}`;
 const mk=(o={},key='hero')=>{const m=new THREE.MeshStandardMaterial({roughness:1,metalness:1,...o});m.userData={u:{tRefl:{value:refl},uRect:{value:new THREE.Vector4(...info.rect)},uAx:{value:new THREE.Vector2(.944,-.330)}}};
  return patch(m,{vHead:'attribute vec4 col;attribute float ev;varying vec4 vC;varying vec2 vU;varying float vE;',vMain:`vC=col;vU=uv;vE=ev;
  #ifdef USE_INSTANCING_COLOR
  vC.rgb*=instanceColor;
  #endif
  `,head,color,rough:'roughnessFactor=gR;',end:'if(int(vC.a+.5)==3&&style<.5){vec3 N=normalize(cross(dFdx(vW),dFdy(vW))),V=normalize(vW-cameraPosition);if(dot(N,V)>0.)N=-N;vec3 r=reflect(V,N);float F=.13+.87*pow(1.-max(dot(-V,N),0.),4.);float up=smoothstep(-.02,.42,r.y+.05*vn(vW.xy*.3));vec3 sk=mix(horizon,zenith,pow(max(r.y,0.),.45));vec3 st=mix(vec3(.20,.18,.16),vec3(.30,.28,.26),vn(vec2(atan(r.x,r.z)*9.,r.y*14.)));gl_FragColor.rgb+=mix(st,sk,up)*F;}if(night>.5&&int(vC.a+.5)==3&&style<.5)gl_FragColor.rgb+=vec3(1.,.62,.28)*.5*step(.5,h21(floor(vec2(vU.x/3.4,vU.y/3.7))+29.));if(int(vC.a+.5)==15&&style<.5)gl_FragColor.rgb+=pow(vC.rgb/255.,vec3(2.2))*1.6;'},key).onBeforeCompile&&metal(m)};
 function metal(m){const f=m.onBeforeCompile;m.onBeforeCompile=s=>{f(s);s.fragmentShader=s.fragmentShader.replace('#include <metalnessmap_fragment>','float metalnessFactor=gM;').replace('#include <lights_fragment_maps>','#include <lights_fragment_maps>\n#if defined(RE_IndirectSpecular)\nradiance*=.28;\n#endif')};return m}
 const dbl=mk({side:THREE.DoubleSide,shadowSide:THREE.DoubleSide},'hero2');
 return{hero:mk(),hero2:dbl}}
