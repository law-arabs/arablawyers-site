// يُشغَّل في صفحة نظام على laws.boe.gov.sa (javascript_tool): يستخرج النص بصيغة import_boe.py
// (@T العنوان، @D أداة الإصدار، @H باب/فصل، @A المادة، ثم سطور النص، و@N تعديلات المادة)
// ويحسب البصمة window.__full، ثم يعرض النص وحده في الصفحة ليُقرأ بـ get_page_text.
// window.__crumb مسار التصنيف في الهيئة (المجال)، والنص يُعرض أجزاءً (window.__show(k)) لا يتجاوز كل منها 47 ألف حرف، يليها @@END وحشو
// يجعل مخرجات get_page_text تُحفظ ملفًا، فتُجمع الأجزاء بـ tools/boe_take.py دون نسخ يدوي.
// يتحمل تداخل عناصر article_item في HTML الهيئة، ويرقّم عناصر ol كما تُعرض.
(async()=>{const bt=document.body.innerText;const ci=bt.lastIndexOf('الوثائق النظامية');window.__crumb=ci<0?'-':bt.slice(ci,ci+90).replace(/\s+/g,' ');
document.querySelectorAll('.article_item ol').forEach(o=>{if(o.closest('.popup-list'))return;const st=+(o.getAttribute('start')||1);[...o.children].forEach((li,i)=>{if(li.tagName==='LI')li.insertBefore(document.createTextNode((st+i)+'. '),li.firstChild)})});
const N=s=>s.split('\n').map(l=>l.replace(/[\s ]+/g,' ').trim()).filter(Boolean);const T=e=>e.textContent.trim().replace(/\s+/g,' ');
const out=['@T|'+T(document.querySelector('h3.center'))];const first=document.querySelector('.article_item');
const h4=first.parentElement.querySelector('h4');if(h4)out.push('@D|'+T(h4));let started=false;
const AI=document.querySelectorAll('.article_item'),last=AI[AI.length-1];
for(const e of document.querySelectorAll('h2,h3,h4,.article_item')){if(e.closest('.popup-list'))continue;
 if(!e.closest('.article_item')&&e!==last&&(last.compareDocumentPosition(e)&Node.DOCUMENT_POSITION_FOLLOWING))continue;
 if(/^تم إضافة/.test(T(e)))continue;
 if(e.classList.contains('article_item')){started=true;continue}
 const it=e.parentElement&&e.parentElement.classList.contains('article_item')?e.parentElement:null;
 if(it){const own=[...it.children].filter(k=>k.tagName==='H3');if(e!==own[own.length-1]){out.push('@H|'+T(e));continue}
  out.push('@A|'+T(e).replace(/\s*[:：]\s*$/,'').trim());const hc=[...it.children].find(k=>k.classList.contains('HTMLContainer'));if(hc)out.push(...N(hc.innerText));
  [...it.querySelectorAll('.popup-list .HTMLContainer')].filter(pl=>pl.closest('.article_item')===it).forEach(pl=>N(pl.innerText).forEach(l=>out.push('@N|'+l)));
 } else if(started||/^\(?(الباب|الفصل|القسم)/.test(T(e))){if(!started&&e===document.querySelector('h3.center'))continue;const t=T(e);if(t&&started)out.push('@H|'+t);else if(t)out.push('@H|'+t)}}
const txt=out.join('\n').replace(/([ً-ِ])ّ/g,'ّ$1');
const H=async s=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s)))].map(b=>b.toString(16).padStart(2,'0')).join('');
const L=txt.split('\n'),B=[];let cur=null;for(const l of L){if(l.startsWith('@A|')){cur=[l];B.push(cur)}else if(/^@[HTD]\|/.test(l))cur=null;else if(cur)cur.push(l)}
const hs=[];for(const b of B)hs.push((await H(b.join('\n'))).slice(0,6));window.__hs=hs;window.__full=(await H(txt)).slice(0,16);window.__txt=txt;
const ch=[];let s=0;while(s<txt.length){let e=s+47000;if(e>=txt.length)e=txt.length;else{e=txt.lastIndexOf('\n@A|',e)+1;if(e<=s)e=s+47000}ch.push(txt.slice(s,e));s=e}window.__ch=ch;
window.__show=k=>{document.body.innerHTML='';const pre=document.createElement('pre');pre.textContent=ch[k]+'\n@@END\n'+'حشو نص للتعبئة فقط\n'.repeat(2600);document.body.appendChild(pre);return ch.length};window.__show(0)})()
