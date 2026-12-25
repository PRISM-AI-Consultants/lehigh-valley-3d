'use strict';
const links=[...document.querySelectorAll('[data-id]')],arts=[...document.querySelectorAll('article')];
const mark=id=>links.forEach(a=>a.dataset.id===id?a.setAttribute('aria-current','true'):a.removeAttribute('aria-current'));
let wait=0;const look=()=>{wait=0;const y=innerHeight*.45;let on='';for(const a of arts){const r=a.getBoundingClientRect();if(r.top<=y&&r.bottom>0)on=a.id}mark(on)};
addEventListener('scroll',()=>{if(!wait)wait=requestAnimationFrame(look)},{passive:true});addEventListener('resize',look);look();
document.querySelectorAll('.copy').forEach(b=>b.addEventListener('click',async()=>{
  const box=document.getElementById(b.dataset.for),said=b.parentElement.querySelector('.said');let ok=false;
  try{await navigator.clipboard.writeText(box.textContent);ok=true}catch{}
  const s=getSelection(),r=document.createRange();
  if(!ok){r.selectNodeContents(box);s.removeAllRanges();s.addRange(r);try{ok=document.execCommand('copy')}catch{}}
  said.textContent=ok?'Copied. Now paste it into your AI chat.':'Your browser blocked copying. The prompt is selected, so copy it yourself.';
  if(ok)s.removeAllRanges();
}));
