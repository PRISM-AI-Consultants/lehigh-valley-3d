// Spanish pages live under /es/. Code keeps English strings as keys; missing keys fall back to English.
import {ES} from './es.js';
export const LANG=document.documentElement.lang==='es'?'es':'en',HOME=LANG==='es'?'/es/':'/';
export const t=(s,...v)=>(LANG==='es'&&ES[s]||s).replace(/\{(\d)\}/g,(_,i)=>v[i]);
