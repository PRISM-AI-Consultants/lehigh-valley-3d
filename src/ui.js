// Page furniture: welcome card, place search, view panel. Map code lives in main.js.
import {t} from './i18n.js';
const $=s=>document.querySelector(s);
// a still of the opening view covers the first seconds of loading, then fades into the live map
const poster=$('#poster'),lift=()=>{if(!poster.classList.contains('up'))return;poster.classList.remove('up');setTimeout(()=>poster.remove(),700)};
const began=()=>{lift();$('#hello').hidden=true;document.body.classList.remove('hello');try{sessionStorage.setItem('lv-hello','1')}catch{}};
let seen=false;try{seen=sessionStorage.getItem('lv-hello')}catch{}
if(seen||location.hash||location.search)began();else{document.body.classList.add('hello');poster.classList.add('up');const t=setInterval(()=>{if(window.LV?.need===0&&LV.n>6||!document.body.classList.contains('hello')){clearInterval(t);lift()}},200)}
$('#hlook').onclick=began;$('#hbuild').onclick=()=>$('#bgo').click();addEventListener('lv-began',began);
const toggle=(b,p)=>{$(b).onclick=()=>{const o=$(p).hidden;$(p).hidden=!o;$(b).setAttribute('aria-expanded',o)}};
toggle('#viewbtn','#nav');$('#cams').addEventListener('click',()=>{began();if(innerWidth<760){$('#nav').hidden=true;$('#viewbtn').setAttribute('aria-expanded',false)}});$('#walkgo').addEventListener('click',began);
const shut=()=>{$('#nav').hidden=true;$('#viewbtn').setAttribute('aria-expanded',false)};$('#clist').addEventListener('click',shut);$('#bgo').addEventListener('click',shut);
// search: the list loads the first time someone uses it, and never leaves the browser
let P=null;const box=$('#find'),list=$('#found');let at=-1,hits=[];
const fold=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f.']/g,'').replace(/\bst\b/g,'street').replace(/\bave?\b/g,'avenue').replace(/\brd\b/g,'road').replace(/\bblvd\b/g,'boulevard').replace(/\bdr\b/g,'drive').replace(/\bln\b/g,'lane').replace(/\bn\b/g,'north').replace(/\bs\b/g,'south').replace(/\be\b/g,'east').replace(/\bw\b/g,'west').replace(/\bmt\b/g,'mount').replace(/[^a-z0-9]+/g,' ').trim();
// the words people use for places the map lists under another name
const ALSO={'abe airport':'lehigh valley international airport',abe:'lehigh valley international airport',lvia:'lehigh valley international airport','iron pigs':'coca cola park',ironpigs:'coca cola park','promenade shops':'promenade saucon valley'};
const ask=v=>{let q=fold(v).replace(/^\d+ (?=[a-z])/,'').replace(/^(?:us|pa|rt|rte|hwy|highway|route) ?(\d+)$/,'route $1').replace(/^i ?(\d+)$/,'interstate $1');return ALSO[q]||q};
const KIND=/^(airport|mall|stadium|library|museum|school|park)$/;
// letters apart, stopping early: catches one slip in a short name and two in a long one
const slip=(a,b)=>{const m=a.length>8?2:1;if(a.length<4||Math.abs(a.length-b.length)>m)return 9;let p=[...Array(b.length+1).keys()];for(let i=1;i<=a.length;i++){const c=[i];for(let j=1;j<=b.length;j++)c[j]=Math.min(p[j]+1,c[j-1]+1,p[j-1]+(a[i-1]!==b[j-1]));if(Math.min(...c)>m)return 9;p=c}return p[b.length]<=m?p[b.length]:9};
const ready=()=>P??=fetch('/places.json').then(r=>r.json()).then(a=>a.map(r=>({r,k:fold(r[0]),t:fold(r[1])}))).catch(()=>{P=null;return[]});
box.onfocus=ready;
const search=box.oninput=async()=>{const q=ask(box.value);const A=await ready();if(ask(box.value)!==q)return;if(q.length<2){close();return}const W=q.split(' ');
 hits=A.map(o=>{const s=o.k+' '+o.t;if(!W.every(w=>s.includes(w)))return null;return{o,s:(o.k===q?0:o.r[4]===3&&KIND.test(q)&&o.k.split(' ').includes(q)?(o.k.includes('international')?.8:1):o.k.startsWith(q)?1:s.startsWith(q)?1.5:o.k.split(' ').some(x=>x.startsWith(W[0]))?2:3)+o.r[4]*.12}}).filter(Boolean).sort((a,b)=>a.s-b.s||a.o.r[0].length-b.o.r[0].length).slice(0,7).map(h=>h.o.r);if(!hits.length&&!/^\d+$/.test(q))hits=A.map(o=>({o,s:slip(q,o.k)+o.r[4]*.12})).filter(h=>h.s<9).sort((a,b)=>a.s-b.s).slice(0,5).map(h=>h.o.r);show()};
const close=()=>{list.hidden=true;hits=[];at=-1;box.setAttribute('aria-expanded',false);box.removeAttribute('aria-activedescendant')};
function show(){at=-1;list.replaceChildren(...(hits.length?hits.map((r,i)=>{const li=document.createElement('li');li.id='f'+i;li.setAttribute('role','option');const b=document.createElement('strong'),s=document.createElement('span');b.textContent=r[0];s.textContent=r[1]||t(['City','Borough or town','Community'][Math.min(r[4],2)]);li.append(b,s);li.onmousedown=e=>e.preventDefault();li.onclick=()=>go(r);return li}):[Object.assign(document.createElement('li'),{textContent:/^\s*\d{5}\s*$/.test(box.value)?t('ZIP codes aren\'t on this map. Try a town, street, park or school.'):t('Nothing by that name here. Try a nearby street, park or school.'),className:'none'})]));list.hidden=false;box.setAttribute('aria-expanded',true)}
function go(r){box.value=r[0];close();box.blur();began();const[E,N]=[r[2],r[3]],d=[2600,1500,900,420,300][r[4]],L=window.LV;G=L.groundAt(E-460000,4496000-N)??110;L.goto({pos:[E-d*.45,N-d*.9,G+d*.62],target:[E,N,G],at:[E-460000,4496000-N,G],fov:42,sun:[208,44]},2200);if(r[4]>2)L.showSpot({x:E-460000,z:4496000-N,title:r[0],on:r[4]===4?r[0]:''})}
box.onkeydown=e=>{if(e.key==='Escape'){close();return}if(e.key==='Enter'){e.preventDefault();const i=Math.max(at,0),h=hits;if(h.length)go(h[i]);else search().then(()=>hits.length&&go(hits[0]));return}if(!hits.length||!/^Arrow(Up|Down)$/.test(e.key))return;e.preventDefault();at=(at+(e.key==='ArrowDown'?1:-1)+hits.length)%hits.length;[...list.children].forEach((l,i)=>l.setAttribute('aria-selected',i===at));box.setAttribute('aria-activedescendant','f'+at)};
box.onblur=()=>setTimeout(close,150);
