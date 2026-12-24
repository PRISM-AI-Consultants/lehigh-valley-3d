// Adds a reviewed block: node tools/add_block.mjs "https://.../#b=CODE"
import fs from 'fs';import {decode} from '../src/blockformat.js';
const b=await decode((process.argv[2]||'').split('#b=').pop().trim());if(!b.name)throw new Error('Give the block a name first');
const id=b.name.toLowerCase().normalize('NFD').replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'').slice(0,40)||'block',f=`blocks/${id}.json`;if(fs.existsSync(f))throw new Error(f+' already exists');
fs.writeFileSync(f,JSON.stringify(b));console.log(f);console.log(`Name: ${b.name}\nBy: ${b.by}\nNote: ${b.note}\nPieces: ${b.items.length}`);
