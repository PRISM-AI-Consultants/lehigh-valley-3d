// Finds a local Chrome or Chromium for tests.
import fs from 'fs';import os from 'os';
const pw=await import('playwright-core');
const base=os.homedir()+'/Library/Caches/ms-playwright/';
const exe=process.env.CHROME||(fs.existsSync(base)?fs.readdirSync(base).filter(d=>/^chromium-\d/.test(d)).flatMap(d=>fs.readdirSync(base+d).filter(x=>x.startsWith('chrome-mac')).flatMap(x=>fs.readdirSync(base+d+'/'+x).filter(a=>a.endsWith('.app')).map(a=>`${base}${d}/${x}/${a}/Contents/MacOS/${a.slice(0,-4)}`)))[0]:undefined);
export const launch=()=>pw.chromium.launch({executablePath:exe,headless:true,args:['--use-angle=metal','--enable-gpu','--ignore-gpu-blocklist']});
