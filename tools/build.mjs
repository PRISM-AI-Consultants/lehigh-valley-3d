import fs from 'fs';import {build} from 'esbuild';import {clean} from '../src/blockformat.js';import './pages.mjs';
const list=fs.readdirSync('blocks').filter(f=>f.endsWith('.json')).sort().map(f=>clean(JSON.parse(fs.readFileSync('blocks/'+f,'utf8'))));
fs.writeFileSync('site/blocks.json',JSON.stringify(list));
await build({entryPoints:['src/app.js'],bundle:true,minify:true,format:'iife',target:'es2022',outfile:'site/app.js',legalComments:'linked'});
console.log('built',list.length,'blocks,',(fs.statSync('site/app.js').size/1024).toFixed(0),'KB app');
