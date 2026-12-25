// Build your block: place pieces, share by link, send in for the public map. Nothing leaves the browser unless the person sends it.
import {PIECES,IDEAS,PAINT,MAX_ITEMS,REACH,clean,encode,decode} from './blockformat.js';
import {geometry} from './pieces.js';
import {pieceMaterial} from './materials.js';
import {t,HOME} from './i18n.js';
const $=s=>document.querySelector(s),KEY='lv-block-1',REPO=window.LV_REPO;
export function initBuilder(o){
 const{THREE,scene,cam,ctl,state,groundAt,hitAt,buildingAt,setCleared,goto,E0,N0}=o;
 const empty=()=>({v:1,name:'',by:'',note:'',at:null,items:[],gone:[]});
 let draft=empty(),on=false,tool=null,sel=-1,past=[],guest=null,card=null,community=[],ghost=null;
 const mat=pieceMaterial();
 const ghostMat=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.9,transparent:true,opacity:.6,depthWrite:false});
 const group=n=>{const g=new THREE.Group();g.name=n;scene.add(g);return g},gDraft=group('draft'),gGuest=group('guest');
 const ring=new THREE.Mesh(new THREE.RingGeometry(1,1.09,56).rotateX(-Math.PI/2),new THREE.MeshBasicMaterial({color:'#ff7a3c',depthTest:false,transparent:true,opacity:.95,toneMapped:false}));ring.renderOrder=20;ring.visible=false;ring.userData.skip=1;scene.add(ring);
 const say=s=>{$('#bsay').textContent=t(s)};
 // ---- drawing
 function fit(m){const u=m.userData,g=groundAt(m.position.x,m.position.z);if(g==null)return;const y=g+u.dy;if(Math.abs(y-m.position.y)>.01){m.position.y=y;state.dirty=true}}
 function draw(g,b){g.clear();if(!b?.at)return;b.items.forEach((it,i)=>{const[id,x,z,y,r,s,c]=it,fl=PIECES[id][2]==='floors',m=new THREE.Mesh(geometry(id,s,c,fl),mat);if(!fl)m.scale.setScalar(s);m.position.set(b.at[0]-E0+x,0,N0-b.at[1]+z);m.rotation.y=-r*Math.PI/180;m.castShadow=m.receiveShadow=true;m.userData={piece:1,i,dy:y,id};fit(m);g.add(m)});state.dirty=true}
 function gone(){const a=[...draft.gone];if(guest)a.push(...guest.gone);for(const c of community)if(c.g.children.length)a.push(...c.b.gone);setCleared(a)}
 function mark(){const m=gDraft.children[sel];ring.visible=on&&!!m;if(m){const s=m.geometry.boundingSphere,k=m.scale.x;ring.position.copy(m.position);ring.position.y+=.25;ring.scale.setScalar(Math.max(1.2,(s.radius+Math.hypot(s.center.x,s.center.z)*.4)*k*1.02))}state.dirty=true}
 function save(){try{localStorage.setItem(KEY,JSON.stringify(draft))}catch{}}
 function remember(all){const{at,items,gone}=draft;past.push(JSON.stringify(all?draft:{at,items,gone}));if(past.length>60)past.shift()}
 // one earlier block is kept, so starting over or remixing never loses work
 const stash=()=>{try{const s=JSON.parse(localStorage.getItem(KEY+'-last'));return s?.at?clean(s):null}catch{return null}};
 function keep(){if(draft.at&&(draft.items.length||draft.gone.length))try{localStorage.setItem(KEY+'-last',JSON.stringify(draft))}catch{}}
 function refresh(){draw(gDraft,draft);gone();mark();panel();save()}
 function panel(){const it=draft.items[sel],p=it&&PIECES[it[0]];$('#bedit').hidden=!it;if(it){$('#bwhat').textContent=t(p[0]);$('#bturn').value=it[4];const s=$('#bsize');s.min=p[3];s.max=p[4];s.step=p[2]==='floors'?1:.05;s.value=it[5];$('#bsizel').textContent=t(p[2]==='floors'?'Floors':'Size')}
  const shown=it?it[6]:paint;document.querySelectorAll('#bpaint button').forEach((b,i)=>b.setAttribute('aria-pressed',i===shown));
  $('#bundo').disabled=!past.length;$('#bnext').disabled=!draft.items.length;$('#bprev').hidden=!stash();$('#bcount').textContent=t('{0} of {1} pieces',draft.items.length,MAX_ITEMS);$('#bshare').disabled=$('#bwalk').disabled=!draft.items.length;$('#sharebox').hidden=true;
  document.querySelectorAll('#bpieces button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.id===tool));$('#bclear').setAttribute('aria-pressed',tool==='clear')}
 // ---- placing
 let paint=0,turn=0;
 const local=p=>[p.x-(draft.at[0]-E0),p.z-(N0-draft.at[1])];
 function spot(h){if(!h)return null;const p=h.point.clone();let dy=0;const g=groundAt(p.x,p.z)??p.y;const n=h.face.normal.clone().transformDirection(h.object.matrixWorld);if(h.object.userData.b||h.object.userData.info){if(n.y>.6)dy=Math.max(0,p.y-g);else p.addScaledVector(n.setY(0).normalize(),1.5)}return{p,dy:dy>1?dy:0}}
 // downtown's parked cars and walls load late on a slow connection, so an idea waits for them before it picks its ground
 function put(s,wide=false,waited=false){const k=tool,w=IDEAS[k]&&!waited&&o.settle(s.p.x,s.p.z);if(w){say('Loading downtown');w.then(()=>{if(on&&tool===k)put(s,wide,true)});return}
  if(draft.items.length>=MAX_ITEMS){say(t('That\'s all {0} pieces. Remove one to add another.',MAX_ITEMS));return}
  if(!draft.at||!draft.items.length)draft.at=[Math.round(s.p.x+E0),Math.round(N0-s.p.z)];const[x,z]=local(s.p);if(Math.hypot(x,z)>REACH){say('That spot is more than a block away. Build closer to your first piece.');return}
  if(IDEAS[tool]){const I=IDEAS[tool][2];if(draft.items.length+I.length>MAX_ITEMS){say(t('There isn\'t room for all of that. Remove a few pieces first.'));return}const a=turn*Math.PI/180,c=Math.cos(a),n=Math.sin(a),L=I.map(([id,dx,dz,,k])=>{const P=PIECES[id],b=geometry(id,P[5],0,P[2]==='floors').boundingBox,m=P[2]==='floors'?1:k;return[dx*c-dz*n,dx*n+dz*c,id==='tree'?1.2:Math.max(.5,Math.min(b.max.x-b.min.x,b.max.z-b.min.z)/2*m)]});
   const ok=tool==='fair'?undefined:(x,z)=>!o.names.onRoad(x,z),
    // best is a spot people can reach: a street close by with no building in between
    site=(x,z)=>{const r=o.names.nearest(x,z,48,()=>true);return!!r&&o.walls.open([x,z],[r.x,r.z])},
    q=o.walls.lot(s.p.x,s.p.z,L,ok,site)||(wide&&o.walls.lot(s.p.x,s.p.z,L,ok,site,260))||(o.names.nearest(s.p.x,s.p.z,130,()=>true)?null:o.walls.lot(s.p.x,s.p.z,L,ok));if(!q){say('There isn\'t enough open ground here. Clear a building first, or tap an open lot.');return}
   const moved=Math.hypot(q[0]-s.p.x,q[1]-s.p.z)>5;if(!draft.items.length)draft.at=[Math.round(q[0]+E0),Math.round(N0-q[1])];const[X,Z]=local({x:q[0],z:q[1]});if(L.some(([p,w])=>Math.hypot(X+p,Z+w)>REACH)){say('That spot is more than a block away. Build closer to your first piece.');return}
   remember();const set=I.map(([id,,,r,k,p],i)=>[id,+(X+L[i][0]).toFixed(1),+(Z+L[i][1]).toFixed(1),0,(r+turn)%360,k,p]);draft.items.push(...set);sel=-1;const nm=t(IDEAS[tool][0]);tool=null;unghost();refresh();say(t(moved?'{0} is in, on the nearest open ground. Tap any piece to change it.':'{0} is in. Tap any piece to move, turn or paint it.',nm));visit({at:draft.at,items:set});return}
  remember();const P=PIECES[tool];draft.items.push([tool,+x.toFixed(1),+z.toFixed(1),+s.dy.toFixed(1),turn,P[5],paint]);sel=draft.items.length-1;say(t('{0} placed. Tap again for another, or drag it to move it.',t(P[0])));unghost();refresh()}
 const pr=new THREE.Raycaster();
 function pieceAt(x,y,g=gDraft){pr.setFromCamera(new THREE.Vector2(x/innerWidth*2-1,1-y/innerHeight*2),cam);return pr.intersectObjects(g.children,false)[0]}
 function close(p,d=150,done,hold){const b=THREE.MathUtils.clamp(d,40,900),v=cam.position.clone().sub(ctl.target).setY(0);if(v.lengthSq()<1)v.set(0,0,1);v.normalize();const g=groundAt(p.x,p.z)??100;let up=.72;if(b<260){const w=v.clone(),Y=new THREE.Vector3(0,1,0),from=p.clone().setY(g+3);const t0=performance.now();find:for(const u of[.72,1.1,1.8,3.2,6])for(let k=0;k<12;k++){v.copy(w).applyAxisAngle(Y,(k%2?1:-1)*Math.ceil(k/2)*.524);const m=phone()?1.42:1;if(u===6||performance.now()-t0>400){up=Math.max(u,2.4);v.copy(w);break find}const eye=new THREE.Vector3(p.x+v.x*b*m,g+b*u,p.z+v.z*b*m),w_=b*.075;if([[0,0],[1,0],[0,1],[0,-1]].every(([f,s])=>o.clearLine(from.clone().add(new THREE.Vector3((v.x*f-v.z*s)*w_,0,(v.z*f+v.x*s)*w_)),eye))){up=u;break find}}}const t=p.clone().addScaledVector(v,phone()?b*.42:0),q=t.clone().addScaledVector(v,b);goto({pos:[q.x+E0,N0-q.z,g+b*up],target:[t.x+E0,N0-t.z,g+2],at:[p.x,p.z,g],fov:42,sun:[208,44],done,hold},1500)}
 const phone=()=>innerWidth<760,far=()=>cam.position.y-(groundAt(cam.position.x,cam.position.z)??100)>650,farAt=h=>far()||!h||h.distance>380,aim=()=>hitAt(phone()?innerWidth/2:innerWidth/2-160,innerHeight*(phone()?.27:.5)),touch=matchMedia('(pointer: coarse)').matches;
 const settled=f=>{const t0=performance.now();(function w(){if(!on)return;if(!o.isReady()&&performance.now()-t0<9000)return setTimeout(w,120);f()})()};
 function tap(x,y){
  if(!on){const h=guest&&pieceAt(x,y,gGuest);return !!h}
  const own=pieceAt(x,y),h=hitAt(x,y);
  if(tool==='clear'){const b=buildingAt(h);if(!b){say(h?.object.userData.info?'Downtown Hamilton Street is modelled by hand, so its buildings stay put.':'Tap a building to clear it.');return true}
   if(draft.gone.length>=20){say('A block can clear up to 20 buildings.');return true}remember();if(!draft.at)draft.at=[Math.round(h.point.x+E0),Math.round(N0-h.point.z)];draft.gone.push(b);tool=null;say('Cleared. Now it\'s your lot. Pick something to build.');refresh();return true}
  if(own&&(!h||own.distance<h.distance+1)){sel=own.object.userData.i;tool=null;say('Drag to move it. Turn, resize or paint it below.');panel();mark();return true}
  if(!h){say('That\'s the sky. Tap the ground.');return true}if(farAt(h)){close(h.point,150);say(tool?'Now tap the exact spot.':'Good spot. Pick a piece to place.');return true}
  if(!tool){sel=-1;panel();mark();say('Pick a piece, then tap where it goes.');return true}
  const s=spot(h);if(s)put(s);return true}
 // drag the chosen piece; listener sits on the parent so it runs before the map controls
 let drag=null;const app=$('#app');
 app.addEventListener('pointerdown',e=>{if(!on||tool==='clear'||e.button)return;const h=pieceAt(e.clientX,e.clientY);if(!h||h.object.userData.i!==sel)return;e.stopPropagation();unghost();drag={id:e.pointerId,moved:false,x:e.clientX,y:e.clientY};app.setPointerCapture(e.pointerId)},true);
 app.addEventListener('pointermove',e=>{if(drag&&e.pointerId===drag.id){e.stopPropagation();if(!drag.moved&&Math.hypot(e.clientX-drag.x,e.clientY-drag.y)<5)return;if(!drag.moved){remember();drag.moved=true}const s=spot(hitAt(e.clientX,e.clientY));if(!s)return;const[x,z]=local(s.p);if(Math.hypot(x,z)>REACH)return;const it=draft.items[sel],m=gDraft.children[sel];it[1]=+x.toFixed(1);it[2]=+z.toFixed(1);it[3]=+s.dy.toFixed(1);m.position.x=s.p.x;m.position.z=s.p.z;m.userData.dy=it[3];fit(m);mark();return}
  if(on&&tool&&tool!=='clear'&&e.pointerType==='mouse'&&!e.buttons&&!far())hover(e.clientX,e.clientY);else if(ghost&&e.buttons)unghost()},true);
 const drop=e=>{if(!drag||e.pointerId!==drag.id)return;e.stopPropagation();const m=drag.moved;drag=null;if(m)refresh()};app.addEventListener('pointerup',drop,true);app.addEventListener('pointercancel',drop,true);
 let hv=null;function hover(x,y){if(hv){hv=[x,y];return}hv=[x,y];requestAnimationFrame(()=>{const[a,b]=hv;hv=null;if(!on||!tool||tool==='clear')return;const h=pieceAt(a,b)?null:hitAt(a,b),s=h&&h.distance<=380?spot(h):null;if(!s)return unghost();if(IDEAS[tool])return unghost();const P=PIECES[tool],fl=P[2]==='floors',g=geometry(tool,P[5],paint,fl);if(!ghost){ghost=new THREE.Mesh(g,ghostMat);ghost.userData.piece=1;scene.add(ghost)}ghost.geometry=g;ghost.rotation.y=-turn*Math.PI/180;ghost.position.set(s.p.x,(groundAt(s.p.x,s.p.z)??s.p.y)+s.dy,s.p.z);state.dirty=true})}
 function unghost(){if(ghost){scene.remove(ghost);ghost=null;state.dirty=true}}
 app.addEventListener('pointerleave',unghost);
 // ---- panel
 const groups=['Ideas',...new Set(Object.values(PIECES).map(p=>p[1]))];
 const showGroup=g=>{document.querySelectorAll('#bgroups button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.g===g));const box=$('#bpieces');box.replaceChildren(...(g==='Ideas'?Object.entries(IDEAS):Object.entries(PIECES).filter(([,p])=>p[1]===g)).map(([id,p])=>{const b=document.createElement('button');b.type='button';b.dataset.id=id;const i=new Image(72,72);i.src=`/pieces/${g==='Ideas'?p[1]:id}.webp`;i.alt='';const l=document.createElement('span');l.textContent=t(p[0]);b.append(i,l);b.onclick=()=>{tool=tool===id?null:id;sel=-1;unghost();say(tool?(farAt(aim())?t('Tap the map to fly in, then tap the exact spot.'):t('{0}: tap where it goes.',t(p[0]))):t('Pick a piece, then tap where it goes.'));panel();mark()};return b}));panel()};
 for(const g of groups){const b=document.createElement('button');b.type='button';b.textContent=t(g);b.dataset.g=g;b.onclick=()=>showGroup(g);$('#bgroups').append(b)}
 PAINT.forEach((c,i)=>{const b=document.createElement('button');b.type='button';b.style.background=c;b.setAttribute('aria-label',t(['Clay','Gold','Leaf','River','Blue','Plum','Cream','Steel'][i]));b.onclick=()=>{paint=i;if(draft.items[sel]){remember();draft.items[sel][6]=i;refresh()}else panel()};$('#bpaint').append(b)});
 let live=false;const edit=(id,k)=>{const el=$(id);el.oninput=()=>{const it=draft.items[sel];if(!it)return;if(!live){remember();live=true}it[k]=+el.value;if(k===4)turn=it[4];const keep=sel;draw(gDraft,draft);sel=keep;mark();save()};el.onchange=()=>{live=false;panel()}};edit('#bturn',4);edit('#bsize',5);
 const remove=()=>{if(sel<0)return;remember();draft.items.splice(sel,1);sel=-1;say('Removed.');refresh()};$('#bdel').onclick=remove;
 $('#bnext').onclick=()=>{if(!draft.items.length)return;tool=null;unghost();sel=(sel+1)%draft.items.length;say(t(touch?'{0}, piece {1} of {2}. Drag to move it.':'{0}, piece {1} of {2}. Arrow keys move it, R turns it.',t(PIECES[draft.items[sel][0]][0]),sel+1,draft.items.length));panel();mark()};
 $('#bcopy').onclick=()=>{const it=draft.items[sel];if(!it||draft.items.length>=MAX_ITEMS)return;remember();const n=[...it];n[1]=Math.min(REACH*.7,n[1]+3);draft.items.push(n);sel=draft.items.length-1;say('Copied. Drag the copy into place.');refresh()};
 $('#bundo').onclick=()=>{if(!past.length)return;draft={...draft,...JSON.parse(past.pop())};sel=-1;fields();say('Undone.');refresh()};
 $('#bclear').onclick=()=>{tool=tool==='clear'?null:'clear';sel=-1;say(tool?'Tap a building to clear it from your version of the map.':'Pick a piece, then tap where it goes.');panel();mark()};
 $('#bnew').onclick=()=>{if(!draft.items.length&&!draft.gone.length)return;keep();remember(true);draft=empty();sel=-1;tool=null;fields();say('Fresh start. Your last block is saved, so you can switch back.');refresh()};
 $('#bmid').onclick=()=>{if(!tool||tool==='clear'){say('Pick a piece first.');return}const h=aim();if(!farAt(h)){const s=spot(h);if(s)put(s,true);return}const p=(h&&h.distance<4000?h.point:ctl.target).clone(),k=tool;say('Flying in to place it.');close(p,150,()=>settled(()=>{if(tool!==k)return;const[x,z]=IDEAS[k]?[p.x,p.z]:o.walls.free(p.x,p.z);put({p:new THREE.Vector3(x,0,z),dy:0},true)}))};
 for(const[id,k]of[['#bname','name'],['#bby','by'],['#bnote','note']])$(id).oninput=e=>{draft[k]=e.target.value;save();$('#sharebox').hidden=true};
 function fields(){$('#bname').value=draft.name;$('#bby').value=draft.by;$('#bnote').value=draft.note}
 // ---- share
 let link='',code='';
 $('#bshare').onclick=async()=>{const b=clean(draft);code=await encode(b);link=`${location.origin}${HOME}#b=${code}`;$('#slink').value=link;$('#sharebox').hidden=false;const nm=b.name||t('My block');
  const body=[t('Block name: {0}',nm),t('By: {0}',b.by||t('not given')),'',t('Open it on the map:'),link,'',t('I made this block and agree to share it under the Open Database License. I\'m 13 or older, or a parent or teacher is sending it for me.'),''].join('\n');
  const gh=new URL(`https://github.com/${REPO}/issues/new`);gh.searchParams.set('template','block.yml');gh.searchParams.set('title',`New block: ${nm}`);gh.searchParams.set('code',code);$('#sgit').href=gh;
  $('#smail').href=`mailto:info@prismaiconsultants.com?subject=${encodeURIComponent(t('New block: {0}',nm))}&body=${encodeURIComponent(body)}`;$('#sshare').hidden=!navigator.share;$('#sharebox').scrollIntoView({block:'nearest'});$('#scopy').focus()};
 $('#scopy').onclick=async()=>{try{await navigator.clipboard.writeText(link)}catch{$('#slink').select();document.execCommand('copy')}$('#scopy').textContent=t('Copied');setTimeout(()=>$('#scopy').textContent=t('Copy link'),1600)};
 $('#sshare').onclick=()=>navigator.share({title:draft.name||t('My block in the Lehigh Valley'),url:link}).catch(()=>{});
 $('#spic').onclick=()=>{ring.visible=false;unghost();o.render(o.LOW?16:48);const a=document.createElement('a');a.download=(draft.name||'my-block').toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'')+'.png';a.href=o.renderer.domElement.toDataURL('image/png');a.click();mark()};
 // ---- opening and closing
 function open(v=true,stay=false){if(v&&o.walk.on)o.walkOff(false);on=v;document.body.classList.toggle('building',v);$('#build').hidden=!v;$('#info').hidden=true;$('#guest').hidden=v||!card;if(!v){tool=null;sel=-1;unghost();if(document.activeElement===document.body||$('#build').contains(document.activeElement))$('#bgo').focus()}else{fields();const d=draft.items.length;if(stay);else if(d&&draft.at)visit(draft);else if(state.alt<36){state.az=208;state.alt=44;o.setSun();$('#az').value=208;$('#alt').value=44}say(stay?'Back to building. Tap any piece to change it.':d?'Welcome back. Your block is where you left it.':farAt(aim())?'Find your spot, then tap the map to fly in.':'Pick a piece, then tap where it goes.')}panel();mark();if(v)$('#btitle').focus({preventScroll:true})}
 function centre(b){const n=b.items.length||1;let x=0,z=0;for(const i of b.items){x+=i[1];z+=i[2]}return new THREE.Vector3(b.at[0]-E0+x/n,0,N0-b.at[1]+z/n)}
 function visit(b,hold){const c=centre(b);let r=24;for(const i of b.items)r=Math.max(r,Math.hypot(b.at[0]-E0+i[1]-c.x,N0-b.at[1]+i[2]-c.z)+(PIECES[i[0]][2]==='floors'?14:6));close(c,r*2.6*Math.max(1,.95*innerHeight/innerWidth),null,hold)}
 $('#bgo').onclick=()=>{open(true);dispatchEvent(new Event('lv-began'))};$('#bdone').onclick=()=>open(false);
  function showCard(b){card=b;$('#gname').textContent=b.name?t(b.name):t('A block in the valley');$('#gby').textContent=b.by?t('Built by {0}',b.by):'';$('#gnote').textContent=b.note?t(b.note):'';$('#guest').hidden=on;visit(b,true); // an early touch must not strand anyone halfway
  // look again once the ground and buildings there have loaded, unless the visitor has moved the map
  const t0=performance.now();let calm=0;(function again(){if(card!==b||on||walk.on||state.touched>t0||performance.now()-t0>30000)return;calm=o.isReady()&&!o.flying()&&groundAt(b.at[0]-E0,N0-b.at[1])!=null?calm+1:0;if(calm<4)return setTimeout(again,150);visit(b)})()}
 function dropGuest(){guest=card=null;gGuest.clear();gone();$('#guest').hidden=true;state.dirty=true}
 function showGuest(b){guest=b;draw(gGuest,b);gone();showCard(b)}
 $('#gclose').onclick=()=>{dropGuest();if(location.hash)history.replaceState(null,'',location.pathname+location.search)};
 $('#gremix').onclick=()=>{const had=draft.items.length;keep();remember(true);draft={...structuredClone(card),name:'',by:'',note:''};dropGuest();sel=-1;history.replaceState(null,'',location.pathname+location.search);refresh();open(true);say(had?'This copy is yours. Your earlier block is saved, so you can switch back.':'This copy is yours. Change anything.')};
 async function fromHash(){if(!location.hash.startsWith('#b=')){if(guest)dropGuest();return}try{const b=await decode(/^#b=([\w-]*)/.exec(location.hash)[1]);open(false);showGuest(b);dispatchEvent(new Event('lv-began'))}catch(e){$('#toast').textContent=t('That block link is broken or cut short. Ask for it again.');$('#toast').hidden=false;setTimeout(()=>$('#toast').hidden=true,6000)}}
 addEventListener('hashchange',fromHash);
 addEventListener('keydown',e=>{if(!on||/^(INPUT|TEXTAREA)$/.test(e.target.tagName)&&e.target.type!=='range')return;const it=draft.items[sel];if(e.key==='Escape'){tool=null;sel=-1;unghost();panel();mark();return}if((e.ctrlKey||e.metaKey)&&e.key==='z'){e.preventDefault();$('#bundo').click();return}if(!it||e.target.type==='range')return;
  if(e.key==='Delete'||e.key==='Backspace'){e.preventDefault();remove()}else if(e.key==='r'){remember();it[4]=(it[4]+15)%360;turn=it[4];const k=sel;refresh();sel=k;panel();mark()}else if(e.key.startsWith('Arrow')){e.preventDefault();remember();const a=ctl.getAzimuthalAngle(),s=e.shiftKey?5:1,dx=e.key==='ArrowRight'?s:e.key==='ArrowLeft'?-s:0,dz=e.key==='ArrowDown'?s:e.key==='ArrowUp'?-s:0,x=it[1]+dx*Math.cos(a)+dz*Math.sin(a),z=it[2]-dx*Math.sin(a)+dz*Math.cos(a);if(Math.hypot(x,z)<REACH){it[1]=+x.toFixed(1);it[2]=+z.toFixed(1)}refresh()}});
 // ---- blocks that were reviewed and added to the public map
 const pin=new THREE.ConeGeometry(.5,1.5,4).rotateX(Math.PI).translate(0,1.9,0),pinM=new THREE.MeshBasicMaterial({color:'#ff7a3c',toneMapped:false});
 async function loadCommunity(){let L=[];try{L=await(await fetch('/blocks.json')).json()}catch{}for(const r of L){try{const b=clean(r),g=group('community'),p=new THREE.Mesh(pin,pinM);p.position.set(b.at[0]-E0,0,N0-b.at[1]);p.userData={skip:1,piece:1};scene.add(p);community.push({b,g,p,c:centre(b)});const li=document.createElement('li'),bt=document.createElement('button'),n=document.createElement('strong'),w=document.createElement('span');bt.type='button';n.textContent=b.name?t(b.name):t('Untitled block');w.textContent=b.by;bt.append(n,w);bt.onclick=()=>{if(guest)dropGuest();showCard(b);dispatchEvent(new Event('lv-began'))};li.append(bt);$('#clist').append(li)}catch(e){console.warn('Skipped a block',e.message)}}$('#cempty').hidden=community.length>0}
 function openAt(x,z){const p=new THREE.Vector3(x,0,z);open(true);if(draft.items.length){keep();remember(true);draft=empty();sel=-1;tool=null;fields();refresh();say('New block here. Your last one is saved, so you can switch back.')}close(p,130)}
 $('#bwalk').onclick=()=>{const c=centre(draft);let r=9;for(const i of draft.items)r=Math.max(r,Math.hypot(draft.at[0]-E0+i[1]-c.x,N0-draft.at[1]+i[2]-c.z)+5);r=Math.min(r+4,38);const v=cam.position.clone().sub(ctl.target).setY(0);if(v.lengthSq()<1)v.set(0,0,1);v.normalize().multiplyScalar(r);open(false);o.walkAt(c.x+v.x,c.z+v.z,[c.x,c.z],null,()=>open(true,true))};
 $('#gwalk').onclick=()=>{const c=centre(card),v=cam.position.clone().sub(ctl.target).setY(0).normalize().multiplyScalar(22);o.walkAt(c.x+v.x,c.z+v.z,[c.x,c.z])};
 const placed=()=>[...gDraft.children,...gGuest.children,...community.flatMap(c=>c.g.children)];
 function tick(){for(const g of[gDraft,gGuest])for(const m of g.children)fit(m);let ch=false;for(const c of community){const d=cam.position.distanceTo(c.c.setY(groundAt(c.c.x,c.c.z)??100)),near=d<1600;if(near&&!c.g.children.length){draw(c.g,c.b);ch=true}else if(!near&&d>2200&&c.g.children.length){c.g.clear();ch=true}for(const m of c.g.children)fit(m);c.p.position.y=c.c.y;c.p.visible=d>420&&d<16000;c.p.scale.setScalar(Math.max(8,d*.016))}if(ch)gone();if(sel>=0&&on){const m=gDraft.children[sel];if(m&&Math.abs(ring.position.y-m.position.y-.25)>.02)mark()}}
 try{const s=JSON.parse(localStorage.getItem(KEY));if(s?.at)draft=clean(s);else if(s)for(const[k,n]of[['name',48],['by',32],['note',240]])if(typeof s[k]==='string')draft[k]=s[k].slice(0,n)}catch{}
 $('#bprev').onclick=()=>{const s=stash();if(!s)return;keep();remember(true);draft=s;sel=-1;tool=null;fields();say('Switched. Press it again to go back.');refresh();visit(draft)};
 showGroup(groups[0]);draw(gDraft,draft);gone();loadCommunity();fromHash();
 return{tap,tick,open,openAt,placed,visit,showGuest,get draft(){return draft},get on(){return on},get picked(){return sel>=0},get guest(){return guest},get community(){return community},group:gDraft,PIECES,geometry,mat,clean,encode,decode}}
