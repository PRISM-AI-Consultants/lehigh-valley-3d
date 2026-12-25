// Walls close to a walker, taken from the loaded building tiles and from the pieces people placed.
export function initWalls({THREE,tiles,groundAt,pieces,trees,cars=()=>[],allowed=()=>true}){
 let at=null,S=[],C=[],stamp='';const NEAR=80,v=new THREE.Vector3();
 const sig=()=>[...tiles].filter(([k,t])=>k[0]==='B'&&t.v?.visible).map(([k,t])=>k+t.v.geometry.index.count).join()+'|'+pieces().length;
 function gather(x,z,R=NEAR){at=[x,z];stamp=sig();S=[];C=[];let no=0;for(const s of trees()?.sets||[]){if(Math.hypot(x-s.c.x,z-s.c.z)>s.R+R)continue;const T=s.T;for(let i=0;i<T.length;i+=5)if(Math.abs(T[i]-x)<R&&Math.abs(T[i+2]-z)<R)C.push([T[i],T[i+2],Math.max(.12,T[i+4]*.075)])}
  for(const[k,t]of tiles){const m=t.v;if(k[0]!=='B'||!m?.visible)continue;const px=m.position.x,pz=m.position.z,py=m.position.y,P=m.geometry.attributes.position.array,K=m.geometry.attributes.kind.array,I=m.geometry.index.array;if(x<px-2200-R||x>px+2200+R||z<pz-2200-R||z>pz+2200+R)continue;
   // whole buildings only: half a footprint would make the inside test wrong
   const A=m.userData.b.a,V0=A.t0,F=A.i,X=(x-px)*8,Z=(z-pz)*8,r=R*8,far=r+3200;let l=null,q=-1,next=0,use=false,near=false,low=false,B=[];const flush=()=>{if(near&&low)for(const s of B)S.push(s);B=[];near=low=false;l=null};
   for(let i=0;i<I.length;i+=3){const a=I[i]*4;if(I[i]>=next){flush();while(q+1<V0.length-1&&F[V0[q+1]]<=I[i])q++;next=q+1<V0.length-1?F[V0[q+1]]:Infinity;use=Math.abs(P[a]-X)<far&&Math.abs(P[a+2]-Z)<far;no++}
    if(!use)continue;if(K[a]!==0){l=null;continue}const b=I[i+1]*4,c=I[i+2]*4;let e=b;if(P[a]===P[b]&&P[a+2]===P[b+2])e=c;const x0=px+P[a]/8,z0=pz+P[a+2]/8,x1=px+P[e]/8,z1=pz+P[e+2]/8;if(x0===x1&&z0===z1)continue;if(l&&(l[0]===x0&&l[1]===z0&&l[2]===x1&&l[3]===z1||l[0]===x1&&l[1]===z1&&l[2]===x0&&l[3]===z0)){l=null;continue}
    if(Math.min(x0,x1)<x+R&&Math.max(x0,x1)>x-R&&Math.min(z0,z1)<z+R&&Math.max(z0,z1)>z-R)near=true;if(py+Math.min(P[a+1],P[b+1],P[c+1])/32<=(groundAt(x0,z0)??1e9)+2.4)low=true;l=[x0,z0,x1,z1,no];B.push(l)}flush()}
  for(const m of pieces()){const id=m.userData.id;if(!['house','shop','homes','glass','mural','truck'].includes(id))continue;const b=m.geometry.boundingBox,q=[[b.min.x,b.min.z],[b.max.x,b.min.z],[b.max.x,b.max.z],[b.min.x,b.max.z]].map(([a,c])=>{v.set(a,0,c).multiply(m.scale).applyQuaternion(m.quaternion).add(m.position);return[v.x,v.z]});no++;q.forEach((p,i)=>S.push([...p,...q[(i+1)%4],no]))}}
 const fresh=(x,z)=>{if(!at||Math.hypot(x-at[0],z-at[1])>30||stamp!==sig())gather(x,z)};
 const gap=(x,z,[a,b,c,d])=>{const u=c-a,w=d-b,k=Math.min(1,Math.max(0,((x-a)*u+(z-b)*w)/(u*u+w*w)));return Math.hypot(x-a-u*k,z-b-w*k)};
 const cross=(p,q,[a,b,c,d])=>{const f=(x,z,X,Z,i,j)=>(X-x)*(j-z)-(Z-z)*(i-x);return f(...p,...q,a,b)*f(...p,...q,c,d)<0&&f(a,b,c,d,...p)*f(a,b,c,d,...q)<0};
 // walking away from a wall is always allowed, so nobody gets stuck
 function clear(x0,z0,x,z,r=.45){fresh(x0,z0);for(const s of S){if(cross([x0,z0],[x,z],s))return false;const g=gap(x,z,s);if(g<r&&g<gap(x0,z0,s))return false}for(const[a,b,q]of C){const g=Math.hypot(x-a,z-b);if(g<q+.4&&g<Math.hypot(x0-a,z0-b))return false}return true}
 function inside(x,z){let n=0,k=-1;for(const[a,b,c,d,id]of S){if(id!==k){if(n%2)return true;n=0;k=id}if(b>z!==d>z&&x<a+(z-b)/(d-b)*(c-a))n++}return n%2===1}
 const roomy=(x,z,w,tr)=>S.every(s=>gap(x,z,s)>w)&&C.every(c=>Math.hypot(x-c[0],z-c[1])>c[2]+tr)&&!inside(x,z)&&allowed(x,z);
 const sees=(p,q)=>!S.some(s=>cross(p,q,s))&&!C.some(([a,b,r])=>gap(a,b,[...p,...q])<r);
 // the open spot nearest to (x,z) where every point in L (offsets with a radius) has room
 const open=(p,q)=>!S.some(s=>cross(p,q,s));
 function lot(x,z,L,ok=()=>true,site=()=>true,max=46){const step=max>46?5:2,bx=[Math.min(...L.map(l=>l[0]-l[2]))-1.5,Math.max(...L.map(l=>l[0]+l[2]))+1.5,Math.min(...L.map(l=>l[1]-l[2]))-1.5,Math.max(...L.map(l=>l[1]+l[2]))+1.5];gather(x,z,max+34);const V=cars().filter(c=>Math.hypot(c[0]-x,c[1]-z)<max+34);for(let r=0;r<=max;r+=step)for(let k=0,m=Math.max(1,Math.round(r*3.2/step));k<m;k++){const a=k/m*6.283,X=x+Math.cos(a)*r,Z=z+Math.sin(a)*r;if(L.every(([p,q,w])=>roomy(X+p,Z+q,w,Math.min(w,1.2))&&ok(X+p,Z+q)&&V.every(c=>Math.hypot(c[0]-X-p,c[1]-Z-q)>2.4+w))&&!V.some(c=>c[0]-X>bx[0]&&c[0]-X<bx[1]&&c[1]-Z>bx[2]&&c[1]-Z<bx[3])&&site(X,Z))return[X,Z]}return null}
 // a place to stand and look at (x,z), as close to the wanted side as the buildings allow
 function stand(x,z,X,Z){gather(x,z);const d=Math.hypot(X-x,Z-z),a0=Math.atan2(Z-z,X-x);for(const f of[1,.75,1.3,.55])for(let k=0;k<24;k++){const a=a0+(k%2?1:-1)*Math.ceil(k/2)*.262,p=[x+Math.cos(a)*d*f,z+Math.sin(a)*d*f];if(roomy(...p,1.2,.8)&&sees(p,[x,z]))return p}return null}
 function free(x,z,under=()=>false){gather(x,z,140);for(const[w,max,no]of[[3.2,46,under],[3.2,110,under],[1.3,46,()=>false]])for(let r=0;r<max;r+=1.5)for(let k=0,m=Math.max(1,Math.round(r*3));k<m;k++){const a=k/m*6.283,X=x+Math.cos(a)*r,Z=z+Math.sin(a)*r;if(roomy(X,Z,w,.9)&&!no(X,Z))return[X,Z]}return[x,z]}
 function reach(x,z,a,max=70){let d=max;const q=[x+Math.sin(a)*max,z-Math.cos(a)*max];for(const s of S)if(cross([x,z],q,s)){let lo=0,hi=max;for(let i=0;i<9;i++){const m=(lo+hi)/2;cross([x,z],[x+Math.sin(a)*m,z-Math.cos(a)*m],s)?hi=m:lo=m}d=Math.min(d,lo)}return d}
 // face down the street when there is one, else the longest open view
 function view(x,z,yaw){if(yaw!=null){const a=reach(x,z,yaw),b=reach(x,z,yaw+Math.PI);if(Math.max(a,b)>14)return a>=b?yaw:yaw+Math.PI}let best=0,w=0;for(let k=0;k<48;k++){const a=k/48*6.283,d=reach(x,z,a);if(d>best){best=d;w=a}}return w}
 return{clear,free,view,inside,lot,stand,sees,open,get count(){return S.length}}}
