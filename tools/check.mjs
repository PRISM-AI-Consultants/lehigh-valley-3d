// Checks blocks, landmarks and the share-link gate. Runs in seconds, needs no browser.
import fs from 'fs';import {execFileSync} from 'child_process';import {clean,encode,decode,PIECES,IDEAS,MAX_ITEMS} from '../src/blockformat.js';
let bad=0;const ok=(n,v)=>{if(!v){bad++;console.log('FAIL',n)}},throws=async f=>{try{await f();return false}catch{return true}};
const base={v:1,at:[460000,4496000],items:[['tree',0,0]]};
ok('round trip',JSON.stringify(await decode(await encode(base)))===JSON.stringify(clean(base)));
for(const[n,b]of Object.entries({'wrong version':{...base,v:2},'no place':{...base,at:null},'off the map':{...base,at:[0,0]},'not a number':{...base,at:['x',4496000]},'unknown piece':{...base,items:[['rocket',0,0]]},'piece name in a list':{...base,items:[[['tree'],0,0]]},'inherited name':{...base,items:[['constructor',0,0]]},'bad position':{...base,items:[['tree',NaN,0]]},'too many':{...base,items:Array(MAX_ITEMS+1).fill(['tree',0,0])},'bad building':{...base,gone:[['../x',1]]},'nothing':null}))ok('refuses '+n,await throws(()=>clean(b)));
const wild=clean({...base,name:'a'.repeat(999),note:'x\u202e\u0000y',evil:1,items:[['homes',1e9,-1e9,1e9,725,1e9,99]]});ok('trims text',wild.name.length===48&&wild.note==='x y'&&!('evil'in wild));ok('limits numbers',JSON.stringify(wild.items[0])==='["homes",250,-250,250,5,14,7]');
for(const s of['','abc','<script>','A'.repeat(20000)])ok('refuses link '+s.slice(0,9),await throws(()=>decode(s)));
const z=new Response(new Blob([' '.repeat(5e6)]).stream().pipeThrough(new CompressionStream('deflate-raw')));ok('refuses a link that unpacks huge',await throws(async()=>decode(Buffer.from(await z.arrayBuffer()).toString('base64url'))));
let n=0;for(const f of fs.readdirSync('blocks').filter(f=>f.endsWith('.json'))){n++;try{const b=clean(JSON.parse(fs.readFileSync('blocks/'+f)));ok(f+' needs a name',b.name)}catch(e){ok(f+': '+e.message,false)}}
for(const id in PIECES)ok('picture for '+id,fs.existsSync(`site/pieces/${id}.webp`));
for(const[id,I]of Object.entries(IDEAS)){ok('idea and piece share the name '+id,!PIECES[id]);ok('idea '+id+' uses known pieces',PIECES[I[1]]&&I[2].every(p=>PIECES[p[0]])&&I[2].length<=MAX_ITEMS)}
let m=0;for(const d of fs.readdirSync('landmarks',{withFileTypes:true}).filter(d=>d.isDirectory())){m++;try{execFileSync('python3',['tools/check_landmark.py',`landmarks/${d.name}/manifest.json`],{stdio:'pipe'})}catch(e){ok(d.name+': '+e.stderr,false)}}
console.log(bad?`${bad} failed`:`All good: ${n} blocks, ${m} landmarks, ${Object.keys(PIECES).length} pieces`);process.exit(bad?1:0);
