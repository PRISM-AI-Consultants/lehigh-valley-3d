import * as THREE from 'three';
// sky light is sampled with real shadows, so the environment map only feeds reflections
THREE.ShaderChunk.lights_fragment_maps=THREE.ShaderChunk.lights_fragment_maps.replace(/iblIrradiance \+= getIBLIrradiance\( geometryNormal \);/g,'');
const v=(x)=>({value:x}),one=new THREE.DataTexture(new Uint8Array([255,255,255,255]),1,1);one.needsUpdate=true;
export const U={sunDir:v(new THREE.Vector3(0,1,0)),sunCol:v(new THREE.Color()),zenith:v(new THREE.Color()),horizon:v(new THREE.Color()),fog:v(1e-5),roads:v(0),style:v(0),ao:v(1),county:v(one),heroRect:v(new THREE.Vector4(0,0,0,0)),camAlt:v(100),wood:v(one),leaf:v(new THREE.Vector3(1,1,1)),season:v(0),night:v(0),tRoad:v(new THREE.DataTexture(new Uint8Array(4),1,1)),roadRect:v(new THREE.Vector4()),tFine:v(new THREE.DataTexture(new Uint8Array(4),1,1)),fineRect:v(new THREE.Vector4())};U.tFine.value.needsUpdate=true;U.tRoad.value.needsUpdate=true;
const COMMON=`
uniform vec3 sunDir,sunCol,zenith,horizon;uniform float night,fog,roads,style,ao,camAlt;uniform sampler2D county,wood;uniform vec3 leaf;uniform float season;uniform vec4 heroRect;varying vec3 vW;
float h21(vec2 p){p=mod(p,719.);p=fract(p*vec2(.12334,.45621));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.x*91.17);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){return vn(p)*.5+vn(p*2.03+7.1)*.25+vn(p*4.1+3.7)*.125+vn(p*8.2+1.3)*.0625;}
bool inHero(vec3 w){return heroRect.z>heroRect.x&&w.x>heroRect.x&&w.x<heroRect.z&&w.z>heroRect.y&&w.z<heroRect.w;}
vec3 air(vec3 c,vec3 w){float d=distance(w,cameraPosition),hz=clamp((w.y+cameraPosition.y)*.5/1400.,0.,3.);float f=1.-exp(-d*fog*exp(-hz));vec3 V=normalize(w-cameraPosition);float s=pow(max(dot(V,sunDir),0.),6.);vec3 a=mix(horizon,zenith,.28)*.82+sunCol*.10*s;return mix(c,a,clamp(f,0.,.94));}
float inC(vec3 w){return texture2D(county,vec2((w.x+36000.)/72000.,(w.z+40000.)/64000.)).r;}
`;
export function patch(m,{vHead='',vMain='',head='',color='',rough='',normal='',end=''},key){
 m.onBeforeCompile=s=>{Object.assign(s.uniforms,U,m.userData.u||{});
  s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vW;\n'+vHead).replace('#include <project_vertex>',`#include <project_vertex>
  {vec4 w_=vec4(transformed,1.);
  #ifdef USE_INSTANCING
  w_=instanceMatrix*w_;
  #endif
  vW=(modelMatrix*w_).xyz;}
  ${vMain}`);
  s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\n'+COMMON+head).replace('#include <color_fragment>','#include <color_fragment>\n'+color).replace('#include <roughnessmap_fragment>','#include <roughnessmap_fragment>\n'+rough).replace('#include <normal_fragment_maps>','#include <normal_fragment_maps>\n'+normal).replace('#include <opaque_fragment>','#include <opaque_fragment>\n'+end+'\ngl_FragColor.rgb=air(gl_FragColor.rgb,vW);')};
 m.customProgramCacheKey=()=>key;return m}
export function terrainMaterial(img,mask,s,l){const m=new THREE.MeshStandardMaterial({roughness:1,metalness:0});m.userData={u:{tImg:v(img),tMask:v(mask),tS:v(s),tS2:v(s),tL:v(l)},mask};m.map=null;
 return patch(m,{vHead:'varying vec2 vT;uniform float tS;',vMain:'vT=position.xz/tS;',head:'varying vec2 vT;uniform sampler2D tImg,tMask,tRoad,tFine;uniform vec4 roadRect,fineRect;uniform float tL,tS2;float wat;',color:`
  if(inHero(vW)&&tL>.5)discard;
  vec3 a=texture2D(tImg,vT).rgb;float fk=0.;vec2 fq=(vW.xz-fineRect.xy)*fineRect.z;if(fineRect.w>.5&&tL>.5){vec2 e=smoothstep(vec2(0.),vec2(.06),fq)*smoothstep(vec2(0.),vec2(.06),1.-fq);vec4 f=texture2D(tFine,fq);fk=e.x*e.y*step(.99,f.a);a=mix(a,f.rgb,fk);}vec4 k=texture2D(tMask,vT);wat=smoothstep(.35,.65,k.r);
  if(season>.5){float L0=dot(a,vec3(.3,.59,.11)),wd=smoothstep(.22,.5,texture2D(wood,vec2((vW.x+36000.)/72000.,(vW.z+40000.)/64000.)).r);float br=smoothstep(.93,1.10,a.r/max(a.g,.004))*(1.-smoothstep(.20,.34,L0));a=mix(a,L0*leaf*(.82+.36*vn(vW.xz*.11)),br*wd*(1.-wat));}
  float dc=distance(vW,cameraPosition);float shore=0.,deep=wat;if(dc<4500.){float e=3.5/tS2;float mx=0.,mn=1.;for(int i=0;i<6;i++){float t=float(i)*1.0472;vec2 o_=vec2(cos(t),sin(t))*e;float q1=texture2D(tMask,vT+o_).r,q2=texture2D(tMask,vT+o_*2.6).r;mx=max(mx,max(q1,q2*.55));mn=min(mn,min(q1,q2+.35));}float nf=1.-smoothstep(2500.,4500.,dc);shore=mx*(1.-wat)*nf;deep=mix(wat,wat*smoothstep(.15,.95,mn),nf);}
  float lum=dot(a,vec3(.3,.59,.11));a=mix(vec3(lum),a,1.12)*1.18;{float fr=smoothstep(2500.,16000.,distance(vW,cameraPosition));a=mix(a,pow(max(a,0.),vec3(1.22))*1.30,fr);a=mix(vec3(dot(a,vec3(.3,.59,.11))),a,1.-.10*fr);}
  float nr=1.-smoothstep(150.,900.,distance(vW,cameraPosition));a*=mix(1.,.80+.42*fbm(vW.xz*1.7),nr*.8);
  {float r_=fbm(vW.xz*.55);a=mix(a,mix(vec3(.085,.070,.048),a,.45)*(.70+.5*r_),shore*smoothstep(.12,.55,shore+.25*r_-.1)*.8);}
  // Close to the ground the aerial photo is soft, so roads, curbs, lawns and paving get drawn texture. Positions come from the road mask and the photo's own color.
  float nd=(1.-smoothstep(90.,420.,dc))*(1.-wat);
  if(nd>.004&&style<.5&&(tL>1.5||roadRect.w>.5&&tL>.5)){vec3 lo=mix(texture2D(tImg,vT,2.6).rgb,texture2D(tFine,fq,1.4).rgb,fk)*1.18;float px=length(fwidth(vW.xz)),f1=1.-smoothstep(.01,.06,px),f2=1.-smoothstep(.04,.3,px),f3=1.-smoothstep(.2,1.4,px);
   vec2 w=vW.xz;float rd=k.g*.2;for(int i=0;i<8;i++){float t=float(i)*.7854;rd+=texture2D(tMask,vT+vec2(cos(t),sin(t))*(1.35/tS2)).g*.1;}float cv=0.,sw=0.;if(roadRect.w>.5){vec2 q=(w-roadRect.xy)*roadRect.z,e=smoothstep(vec2(0.),vec2(.05),q)*smoothstep(vec2(0.),vec2(.05),1.-q);cv=e.x*e.y;vec2 r=texture2D(tRoad,q).rg*.4;for(int i=0;i<4;i++){float t=float(i)*1.5708+.785;r+=texture2D(tRoad,q+vec2(cos(t),sin(t))*.42*roadRect.z).rg*.15;}rd=mix(rd,r.r,cv);sw=r.g;}float ew=max(fwidth(rd)*.8,.02);float road=smoothstep(.5-ew,.5+ew,rd),curb=smoothstep(.20,.30,rd)*(1.-smoothstep(.44,.52,rd));
   float g1=vn(w*31.),g2=vn(w*9.),g3=vn(w*2.3),ll=dot(lo,vec3(.3,.59,.11));
   float lr=mix(ll,dot(texture2D(tImg,vT,2.6).rgb,vec3(.3,.59,.11))*1.18,fk);vec3 asp=mix(vec3(.125,.127,.132),vec3(lr)*vec3(.98,1.,1.03),.42)*(1.+(g1-.5)*.34*f1+(g2-.5)*.14*f2+(g3-.5)*.16*f3);{float pt=smoothstep(.62,.66,vn(w*.23+9.));asp*=1.-.09*pt*f3;}
   float gx=a.g-max(a.r,a.b*1.02),gr=mix(smoothstep(-.004,.022,gx),smoothstep(.005,.011,gx+((g2-.5)*.011+(g1-.5)*.007)*f2),f2*fk);vec3 gc=mix(lo,vec3(ll)*vec3(.78,1.16,.48),.45);float bl=vn(w*vec2(47.,23.)+g2*3.)*.6+vn(w*vec2(21.,53.))*.4;vec3 lawn=gc*(1.+(bl-.5)*1.25*f1+(g2-.5)*.55*f2+(g3-.5)*.38*f3);
   vec3 pave=mix(lo,a,mix(.35,.75,fk))*mix(1.,.74,smoothstep(.22,.55,ll)*fk)*(1.+(g1-.5)*.16*f1+(g2-.5)*.10*f2);
   vec3 near_=mix(pave,lawn,gr);{float r2=0.;for(int i=0;i<8;i++){float t=float(i)*.7854+.39;r2+=texture2D(tMask,vT+vec2(cos(t),sin(t))*(3.4/tS2)).g*.125;}float jx=max(1.-smoothstep(.0,.03+px,abs(fract(w.x/1.5)-.5)*1.5),1.-smoothstep(.0,.03+px,abs(fract(w.y/1.5)-.5)*1.5));vec3 cn=vec3(.36,.35,.325)*(.86+.18*g2+.12*(g1-.5)*f1)*(1.-.22*jx*f2);near_=mix(near_,cn,mix(smoothstep(.05,.13,r2)*(1.-gr*.9)*.8,smoothstep(.35,.65,sw)*.92,cv));}
   near_=mix(near_,vec3(.40,.39,.365)*(.92+.16*g2),curb*.62*smoothstep(.08,.2,ll));near_=mix(near_,asp,road);
   a=mix(a,near_,nd*mix(.55,1.,f2));}
  a=mix(a,mix(mix(vec3(.088,.086,.058),vec3(.034,.056,.052),deep),a,.20),wat);
  if(style<.5)a=mix(a,vec3(.80,.62,.36),smoothstep(.25,.75,k.g)*roads*.75);
  else{vec3 c=mix(vec3(.60,.585,.55),vec3(.50,.52,.47),smoothstep(100.,420.,vW.y));c=mix(c,vec3(.80,.78,.73),k.g*.85);c=mix(c,vec3(.40,.38,.36),k.b*.6);c=mix(c,vec3(.12,.23,.30),wat);a=c;}
  float c_=inC(vW);float g=dot(a,vec3(.3,.59,.11));a=mix(mix(vec3(g),a,.25)*.62+.02,a,c_);
  diffuseColor.rgb=a;`,rough:'roughnessFactor=mix(1.,.24,wat*(1.-step(1.5,style)*.5));',
  normal:`if(wat>.01){vec2 q=vW.xz*.22;float e=.6;float n0=fbm(q),nx=fbm(q+vec2(e,0.)),nz=fbm(q+vec2(0.,e));vec3 wn=normalize(vec3((n0-nx)*.05,1.,(n0-nz)*.05));normal=normalize(mix(normal,(viewMatrix*vec4(wn,0.)).xyz,wat));}`,end:'if(night>.5&&style<.5){float rr=texture2D(tMask,vT,1.).g*(1.-wat)*inC(vW);gl_FragColor.rgb+=vec3(1.,.60,.26)*rr*(.018+.55*pow(vn(vW.xz*.045),4.)+.05*smoothstep(300.,1500.,distance(vW,cameraPosition)));}'},'terrain')}
export function terrainDepth(){const m=new THREE.MeshDepthMaterial({depthPacking:THREE.BasicDepthPacking});m.onBeforeCompile=s=>{Object.assign(s.uniforms,{heroRect:U.heroRect});s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vW;').replace('#include <project_vertex>','#include <project_vertex>\nvW=(modelMatrix*vec4(transformed,1.)).xyz;');s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 vW;uniform vec4 heroRect;').replace('#include <clipping_planes_fragment>','if(heroRect.z>heroRect.x&&vW.x>heroRect.x&&vW.x<heroRect.z&&vW.z>heroRect.y&&vW.z<heroRect.w)discard;')};m.customProgramCacheKey=()=>'tdepth';return m}
export const SRC_COL=['#888888','#2f7d8c','#7fb7b4','#c9a227','#d98c3a','#b5483a','#1d4e74'];
const evid=SRC_COL.map(c=>{const k=new THREE.Color(c);return`vec3(${k.r.toFixed(3)},${k.g.toFixed(3)},${k.b.toFixed(3)})`});
export function buildingMaterial(img){const m=new THREE.MeshStandardMaterial({roughness:.85,metalness:0});m.userData={u:{tImg:v(img)}};
 return patch(m,{vHead:'attribute vec4 kind;varying vec4 vK;varying vec2 vF;varying vec2 vT;',vMain:'vK=kind;vF=uv/16.;vT=vec2(position.x,position.z)/32000.+.5;',head:`varying vec4 vK;varying vec2 vF;varying vec2 vT;uniform sampler2D tImg;float glz,lit;
 vec3 pal(float s,float r){vec3 b=r<.22?vec3(.36,.16,.11):r<.40?vec3(.44,.24,.17):r<.55?vec3(.58,.52,.43):r<.72?vec3(.66,.64,.59):r<.86?vec3(.50,.47,.42):vec3(.34,.33,.31);
  if(s<1.5&&s>.5||s<.5){float q=fract(r*7.3);b=mix(b,q<.62?vec3(.50,.475,.43):q<.74?vec3(.36,.39,.40):q<.86?vec3(.47,.40,.30):vec3(.62,.60,.56),step(.45,q)*.8);}if(s>3.5&&s<4.5||s>7.5)b=mix(vec3(.47,.46,.43),vec3(.36,.385,.40),r);if(s>4.5&&s<5.5)b=vec3(.45,.40,.34);return b;}`,color:`
  float sd=vK.w/255.,wall=1.-step(.5,vK.x);vec3 c;glz=0.;lit=0.;float dist=distance(vW,cameraPosition);
  if(wall>.5){c=pal(vK.y,sd)*.86;c*=.93+.14*fbm(vW.xz*.35+vW.y*.3);
   float fh=vK.y>1.5&&vK.y<4.5?3.7:3.0,fw=vK.y>3.5&&vK.y<4.5?6.:mix(2.4,3.4,fract(sd*5.7));vec2 q=vec2(vF.x/fw,(vF.y-1.0)/fh),f=fract(q);vec2 w=fwidth(q)*.75+.0001;
   vec2 ww=vK.y>2.5&&vK.y<3.5?vec2(.40,.33):vec2(.21,.27);
   vec2 a=smoothstep(.5-ww-w,.5-ww+w,f)*(1.-smoothstep(.5+ww-w,.5+ww+w,f));float win=a.x*a.y*step(0.,q.y);float fade=1.-smoothstep(.35,.9,max(w.x,w.y));win=mix(ww.x*ww.y*3.2,win,fade);
   if(vK.y>6.5)win*=.0;glz=win*fade;{float on_=step(.58,h21(floor(q)+vec2(sd*331.,sd*97.)));lit=mix(ww.x*ww.y*1.4,win*on_,fade)*step(vK.y,6.5)*(.55+.45*h21(floor(q)*1.7+3.));}float nb=1.-smoothstep(120.,380.,dist);vec3 gl=vec3(.055,.068,.08);
   if(nb>.01&&style<.5&&vK.y<6.5){vec2 id=floor(q),m=abs(f-.5)*vec2(fw,fh),hw=ww*vec2(fw,fh),e=fwidth(vF)*.75+.002;float hs=h21(id+vec2(sd*331.,sd*97.)),home=1.-step(1.5,vK.y),lp=1.-smoothstep(.02,.10,e.y),up=step(0.,q.y);
    // brick courses or lap siding
    float bk=step(sd,.40)*(1.-step(3.5,vK.y));if(bk>.5){vec2 b=vF/vec2(.215,.078);b.x+=.5*mod(floor(b.y),2.);vec2 bf=abs(fract(b)-.5);float jt=max(smoothstep(.44,.5,bf.x),smoothstep(.36,.5,bf.y));c*=mix(1.,.90+.24*h21(floor(b)),lp*nb);c=mix(c,vec3(.42,.39,.35),jt*.45*lp*nb);}
    else if(home>.5){float l=fract(vF.y/.19);c*=1.-.20*(1.-smoothstep(.0,.16,l))*(1.-smoothstep(.03,.14,e.y))*nb;}
    // glass, blinds, sash bars, trim and sill
    vec2 o=m-hw;float inn=max(o.x,o.y),fr=(1.-smoothstep(.085-e.x,.085+e.x,inn))*up;float gy=clamp((f.y-.5)/ww.y*.5+.5,0.,1.);gl=mix(vec3(.030,.038,.046),vec3(.13,.17,.21),gy*gy*.8+.2*hs);float bd=step(.45,hs)*step(1.-(.25+.6*fract(hs*9.1)),gy);gl=mix(gl,vec3(.40,.385,.35),bd*.55*home);
    float bar=max(1.-smoothstep(.022,.022+e.y,abs((f.y-.5)*fh)),(1.-smoothstep(.02,.02+e.x,m.x))*(1.-home));vec3 tr=bk>.5?vec3(.60,.585,.545):mix(vec3(.66,.65,.62),c*.72,step(.8,sd));gl=mix(gl,tr*.9,bar*.85);
    c=mix(c,tr,fr*nb*.9);float sy=(.5-f.y)*fh-hw.y;c=mix(c,tr*.55,(1.-smoothstep(.0,.02,abs(sy-.17)-.045))*(1.-smoothstep(0.,.02,m.x-hw.x-.12))*nb*up);
    // a front door in some ground floor bays, and a stone base
    float door=home*step(abs(id.y),.5)*step(mod(id.x+floor(sd*37.),4.),.5);if(door>.5){vec2 d=vec2(m.x,vF.y);float dd=(1.-smoothstep(.46,.46+e.x,d.x))*(1.-smoothstep(2.12,2.12+e.y,d.y))*smoothstep(.30-e.y,.30+e.y,d.y),dt=(1.-smoothstep(.60,.60+e.x,d.x))*(1.-smoothstep(2.28,2.28+e.y,d.y));vec3 dc_=fract(sd*13.)<.3?vec3(.20,.045,.035):fract(sd*13.)<.6?vec3(.04,.075,.10):vec3(.12,.08,.05);
     float pn=smoothstep(.0,.03,abs(abs(d.x)-.21)-.11)*1.;float dn=nb;vec3 dw=mix(c,tr,dt);dw=mix(dw,dc_*(1.+.35*pn),dd);float cell=1.-smoothstep(hw.x+.3,hw.x+.32,m.x);c=mix(c,dw,dn*cell);win=mix(win,0.,dn*step(d.y,2.3+.0)*cell);win*=1.-dn*(1.-step(2.3,d.y));}
    float bs=1.-smoothstep(.42,.42+e.y,vF.y);c=mix(c,vec3(.33,.32,.30)*(.85+.3*vn(vF*7.)),bs*nb*.85*(1.-door));}
   c=mix(c,gl,win*.92);c*=mix(1.,.62+.38*smoothstep(0.,3.5,vF.y),ao);
  }else{c=texture2D(tImg,vT).rgb;float g=dot(c,vec3(.3,.59,.11));vec3 al=vK.x>1.5?mix(vec3(.16,.155,.15),vec3(.27,.23,.20),sd):vec3(.42,.415,.40);c=mix(c*1.15,al,.32);c=mix(vec3(dot(c,vec3(.3,.59,.11))),c,.75);c*=.94+.12*vn(vW.xz*1.3);
   float rn=1.-smoothstep(60.,260.,dist);if(rn>.01&&style<.5&&vK.x>1.5){vec3 sh=mix(vec3(.085,.088,.095),vec3(.17,.125,.10),fract(sd*3.7));float cs=fract(vW.y/.13),lf=1.-smoothstep(.02,.09,fwidth(vW.y));sh*=(.85+.3*vn(vW.xz*vec2(3.1,3.1)+floor(vW.y/.13)*7.))*(1.-.35*(1.-smoothstep(0.,.18,cs))*lf);c=mix(c,sh,rn*.86);}}
  if(style>.5)c=vec3(.80,.78,.74);
  if(style>1.5){float s=vK.z;c=s<1.5?${evid[1]}:s<2.5?${evid[2]}:s<3.5?${evid[3]}:s<4.5?${evid[4]}:s<5.5?${evid[5]}:${evid[6]};}
  float c_=inC(vW);c=mix(mix(vec3(dot(c,vec3(.33))),c,.25)*.62,c,c_);diffuseColor.rgb=c;`,rough:'roughnessFactor=mix(roughnessFactor,.12,glz*(1.-step(.5,style)));',end:'if(night>.5&&style<1.5)gl_FragColor.rgb+=mix(vec3(1.,.55,.20),vec3(1.,.78,.48),fract(vK.w*.137))*lit*.85*inC(vW);'},'bld')}
export function treeMaterial(){const m=new THREE.MeshStandardMaterial({roughness:.95,metalness:0});m.userData={u:{}};
 return patch(m,{vHead:'varying float vR,vL;varying vec3 vO;',vMain:'vR=fract(instanceMatrix[3].x*.137+instanceMatrix[3].z*.071);vL=length(position.xz)<.075&&position.y<.72?min(position.y,.1):position.y;vO=mat3(instanceMatrix)*vec3(position.x,(position.y-.6)*2.2,position.z);',head:'varying float vR,vL;varying vec3 vO;',color:`vec3 c=vL<.16?vec3(.10,.075,.05):mix(vec3(.055,.095,.028),vec3(.115,.150,.045),vR);if(vL>=.16){float n=(fbm(vW.xz*1.9)+fbm(vW.xy*1.9+7.)+fbm(vW.zy*1.9+13.))/3.;float n2=(vn(vW.xz*6.)+vn(vW.xy*6.+3.)+vn(vW.zy*6.+5.))/3.;float td=distance(vW,cameraPosition),nt=1.-smoothstep(60.,220.,td),n3=nt>.01?(vn(mat2(.8,.6,-.6,.8)*vW.xz*15.)+vn(mat2(.7,.71,-.71,.7)*vW.xy*17.+3.)+vn(mat2(.5,.87,-.87,.5)*vW.zy*16.+5.))/3.:.5;vec3 tn=normalize(mix(cross(dFdx(vW),dFdy(vW)),vO,nt));tn=normalize(tn);if(style<.5&&abs(dot(tn,normalize(vW-cameraPosition)))<.42*n2+.10*n+nt*(n3-.45)*.75)discard;c*=.25+1.1*n+.75*n2;c*=mix(1.,.45+1.1*smoothstep(.3,.68,n3),nt);c*=.6+.55*vL;}if(style>.5)c=vec3(.52,.56,.47);if(style>1.5)c=${evid[6]};diffuseColor.rgb=c;`,normal:`if(vL>=.16){float q_=1.-smoothstep(60.,260.,distance(vW,cameraPosition));if(q_>.01){vec3 b_=vec3(vn(vW.xy*5.),vn(vW.yz*5.+3.),vn(vW.zx*5.+7.))-.5;normal=normalize(mix(normal,normalize((viewMatrix*vec4(normalize(vO)+b_*1.5,0.)).xyz),q_*.85));}}`},'tree')}
export function bridgeMaterial(){const m=new THREE.MeshStandardMaterial({roughness:.9,metalness:0});m.userData={u:{}};
 return patch(m,{vHead:'attribute vec4 col;varying vec4 vC;',vMain:'vC=col;',head:'varying vec4 vC;',color:`vec3 c=pow(vC.rgb/255.,vec3(2.2))*(.86+.24*fbm(vW.xz*.7));if(style>.5)c=vec3(.74,.72,.68);if(style>1.5)c=vC.a<1.5?${evid[1]}:vC.a>6.5?vec3(.62,.60,.02):vC.a>5.5?${evid[6]}:${evid[5]};float c_=inC(vW);c=mix(mix(vec3(dot(c,vec3(.33))),c,.25)*.62,c,c_);diffuseColor.rgb=c;`},'bridge')}
export function skyMaterial(){return new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,depthTest:false,uniforms:U,vertexShader:'varying vec3 d;void main(){d=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:`uniform vec3 sunDir,sunCol,zenith,horizon;uniform float night;varying vec3 d;
 float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
 void main(){vec3 v=normalize(d);float h=max(v.y,0.);vec3 c=mix(horizon,zenith,(pow(h+.06,.5)-.245)/.785);if(night>.5&&h>.03){vec3 g=v*170.;vec2 q=vec2(atan(v.x,v.z)*85.,h*150.);float r=h21(floor(q)+7.);vec2 f=fract(q)-.5;c+=vec3(.75,.82,1.)*step(.965,r)*smoothstep(.16,.02,length(f))*smoothstep(.03,.25,h)*(.25+.7*fract(r*37.));}float s=max(dot(v,sunDir),0.);c+=sunCol*(.10*pow(s,8.)+.35*pow(s,220.)+6.*smoothstep(.99994,.99997,s));
 if(h>.02){vec2 p=v.xz/(v.y+.12)*1.4;float n=0.,a=.5;for(int i=0;i<6;i++){n+=a*vn(p);p=p*2.07+vec2(3.1,1.7);a*=.5;}float cl=smoothstep(.52,.82,n)*smoothstep(.02,.22,h);c=mix(c,(horizon*.75+sunCol*.22),cl*.55);}
 if(v.y<0.)c=mix(horizon,mix(horizon,zenith,.28)*.82,smoothstep(0.,.4,-v.y));gl_FragColor=vec4(c,1.);}`,toneMapped:false})}
export function pieceMaterial(o={}){const m=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.82,metalness:0,...o});m.onBeforeCompile=s=>{s.uniforms.night=U.night;s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nuniform float night;').replace('#include <opaque_fragment>','if(night>.5&&vColor.r>.5&&vColor.b<.36)outgoingLight+=vec3(1.,.72,.36)*2.2;\n#include <opaque_fragment>')};return m}
export {heroMaterials} from './hero.js';
