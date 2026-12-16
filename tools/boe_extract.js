(()=>{const N=s=>s.split('\n').map(l=>l.replace(/[\s ]+/g,' ').trim()).filter(Boolean);
const first=document.querySelector('.article_item');const P=first.parentElement;const out=[];
out.push('@T|'+document.querySelector('h3.center').textContent.trim().replace(/\s+/g,' '));
const h4=P.querySelector('h4');if(h4)out.push('@D|'+h4.textContent.trim().replace(/\s+/g,' '));
let started=false;
for(const c of P.children){if(c===first)started=true;
 if(c.classList.contains('article_item')){const h=c.querySelector('h3').textContent.trim().replace(/\s+/g,' ').replace(/[:：]\s*$/,'');out.push('@A|'+h);
  const hc=[...c.children].find(k=>k.classList.contains('HTMLContainer'));if(hc)out.push(...N(hc.innerText));
  c.querySelectorAll('.popup-list .HTMLContainer').forEach(pl=>N(pl.innerText).forEach(l=>out.push('@N|'+l)))
 } else if(started&&/^H[2-6]$/.test(c.tagName)){const t=c.textContent.trim().replace(/\s+/g,' ');if(t)out.push('@H|'+t)}
 else if(!started&&/^H[2-6]$/.test(c.tagName)&&/^(الباب|الفصل|القسم)/.test(c.textContent.trim())){out.push('@H|'+c.textContent.trim().replace(/\s+/g,' '))}
}
window.__txt=out.join('\n');return out.length})()
