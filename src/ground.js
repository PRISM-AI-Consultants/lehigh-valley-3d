// Crisp roads and sidewalks near the camera, painted from street centrelines onto one canvas that follows you.
export function initGround({THREE,names,cam,groundAt,state,U,LOW}){
 const n=LOW?1024:2048,span=LOW?700:1024,cv=document.createElement('canvas');cv.width=cv.height=n;const g=cv.getContext('2d'),tex=new THREE.CanvasTexture(cv);tex.flipY=false;tex.colorSpace=THREE.NoColorSpace;tex.anisotropy=8;let last='';
 return()=>{const c=cam.position,on=c.y-(groundAt(c.x,c.z)??100)<520;if(!on){if(U.roadRect.value.w){U.roadRect.value.w=0;state.dirty=true}return}
  const x=Math.round(c.x/80)*80-span/2,z=Math.round(c.z/80)*80-span/2,h=span/2;names.ensure(x+h,z+h,h);const k=[x,z,names.version].join();if(k===last)return;last=k;
  g.globalCompositeOperation='source-over';g.fillStyle='#000';g.fillRect(0,0,n,n);const s=n/span;g.lineCap=g.lineJoin='round';const W=names.within(x,z,x+span,z+span);
  const line=(w,q)=>{const P=w.P;g.lineWidth=q*s;g.beginPath();for(let i=0;i<P.length;i+=2)g[i?'lineTo':'moveTo']((P[i]-x)*s,(P[i+1]-z)*s);g.stroke()};
  g.strokeStyle='#0f0';for(const w of W)if(w.side)line(w,w.w+5.2);g.globalCompositeOperation='lighter';g.strokeStyle='#f00';for(const w of W)line(w,w.w);
  tex.needsUpdate=true;U.tRoad.value=tex;U.roadRect.value.set(x,z,1/span,1);state.dirty=true}}
