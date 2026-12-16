// يُشغَّل في صفحة نظام على laws.boe.gov.sa: يستخرج النص بصيغة import_boe.py ويحسب البصمات ويعرض النص وحده في الصفحة
(async()=>{const N=s=>s.split('\n').map(l=>l.replace(/[\s ]+/g,' ').trim()).filter(Boolean);
const first=document.querySelector('.article_item');const P=first.parentElement;const out=[];
out.push('@T|'+document.querySelector('h3.center').textContent.trim().replace(/\s+/g,' '));
const h4=P.querySelector('h4');if(h4)out.push('@D|'+h4.textContent.trim().replace(/\s+/g,' '));
let started=false;
for(const c of P.children){if(c===first)started=true;
 if(c.classList.contains('article_item')){const h=c.querySelector('h3').textContent.trim().replace(/\s+/g,' ').replace(/[:：]\s*$/,'');out.push('@A|'+h);
  const hc=[...c.children].find(k=>k.classList.contains('HTMLContainer'));if(hc)out.push(...N(hc.innerText));
  c.querySelectorAll('.popup-list .HTMLContainer').forEach(pl=>N(pl.innerText).forEach(l=>out.push('@N|'+l)));
 } else if(/^H[2-6]$/.test(c.tagName)&&(started||/^(الباب|الفصل|القسم)/.test(c.textContent.trim()))){const t=c.textContent.trim().replace(/\s+/g,' ');if(t)out.push('@H|'+t)}}
const txt=out.join('\n').replace(/([ً-ِ])ّ/g,'ّ$1');
const H=async s=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s)))].map(b=>b.toString(16).padStart(2,'0')).join('');
const L=txt.split('\n'),B=[];let cur=null;for(const l of L){if(l.startsWith('@A|')){cur=[l];B.push(cur)}else if(/^@[HTD]\|/.test(l))cur=null;else if(cur)cur.push(l)}
const hs=[];for(const b of B)hs.push((await H(b.join('\n'))).slice(0,6));const full=(await H(txt)).slice(0,16);
window.__hs=hs;document.body.innerHTML='';const pre=document.createElement('pre');pre.textContent=txt;document.body.appendChild(pre);
return B.length+' '+txt.length+' '+full})()
