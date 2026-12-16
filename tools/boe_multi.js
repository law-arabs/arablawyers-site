// نسخ عدة أنظمة من هيئة الخبراء في دفعة واحدة (يُشغَّل في أي صفحة من laws.boe.gov.sa وأنت مسجّل).
// window.__multi(['guid',...]) يجلب كل صفحة، ويستخرج نصها بنفس قواعد boe_extract.js داخل عنصر مخفي في الصفحة،
// ويحسب بصمة SHA-256 لكل نظام، ثم يعرض الأجزاء (≤47 ألف حرف) بـ window.__show(k).
// كل نظام يبدأ بسطر: @@LAW|GUID|البصمة16|الحالة|المسار (الوثائق النظامية ...)
window.__extRoot = async function (root) {
  const bt = root.innerText; const ci = bt.lastIndexOf('الوثائق النظامية');
  const crumb = ci < 0 ? '-' : bt.slice(ci, ci + 160).replace(/\s+/g, ' ');
  root.querySelectorAll('.article_item ol').forEach(o => { if (o.closest('.popup-list')) return; const st = +(o.getAttribute('start') || 1); [...o.children].forEach((li, i) => { if (li.tagName === 'LI') li.insertBefore(document.createTextNode((st + i) + '. '), li.firstChild) }) });
  const N = s => s.split('\n').map(l => l.replace(/[\s ]+/g, ' ').trim()).filter(Boolean); const T = e => e.textContent.trim().replace(/\s+/g, ' ');
  const h3c = root.querySelector('h3.center'); if (!h3c) return null;
  const out = ['@T|' + T(h3c)]; const first = root.querySelector('.article_item'); if (!first) return null;
  const h4 = first.parentElement.querySelector('h4'); if (h4) out.push('@D|' + T(h4)); let started = false;
  const AI = root.querySelectorAll('.article_item'), last = AI[AI.length - 1];
  for (const e of root.querySelectorAll('h2,h3,h4,.article_item')) {
    if (e.closest('.popup-list')) continue;
    if (!e.closest('.article_item') && e !== last && (last.compareDocumentPosition(e) & Node.DOCUMENT_POSITION_FOLLOWING)) continue;
    if (/^تم إضافة/.test(T(e))) continue;
    if (e.classList.contains('article_item')) { started = true; continue }
    const it = e.parentElement && e.parentElement.classList.contains('article_item') ? e.parentElement : null;
    if (it) {
      const own = [...it.children].filter(k => k.tagName === 'H3'); if (e !== own[own.length - 1]) { out.push('@H|' + T(e)); continue }
      out.push('@A|' + T(e).replace(/\s*[:：]\s*$/, '').trim()); const hc = [...it.children].find(k => k.classList.contains('HTMLContainer')); if (hc) out.push(...N(hc.innerText));
      [...it.querySelectorAll('.popup-list .HTMLContainer')].filter(pl => pl.closest('.article_item') === it).forEach(pl => N(pl.innerText).forEach(l => out.push('@N|' + l)));
    } else if (started || /^\(?(الباب|الفصل|القسم)/.test(T(e))) { if (!started && e === h3c) continue; const t = T(e); if (t) out.push('@H|' + t) }
  }
  const txt = out.join('\n').replace(/([ً-ِ])ّ/g, 'ّ$1');
  const hex = [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(txt)))].map(b => b.toString(16).padStart(2, '0')).join('');
  const sm = bt.match(/الحالة\s*\n?\s*([^\n]{1,40})/); return { crumb, txt, hash: hex.slice(0, 16), status: sm ? sm[1].trim() : '' };
};
window.__multi = async function (guids) {
  const res = [], fails = [];
  for (const g of guids) {
    try {
      const r = await fetch('/BoeLaws/Laws/LawDetails/' + g + '/1'); const html = await r.text();
      const doc = new DOMParser().parseFromString(html, 'text/html');
      const box = document.createElement('div'); box.style.cssText = 'position:absolute;left:-200000px;top:0;width:1000px';
      box.append(...[...doc.body.childNodes].filter(n => n.nodeName !== 'SCRIPT').map(n => document.importNode(n, true)));
      document.body.appendChild(box);
      const x = await window.__extRoot(box); box.remove();
      if (!x) { fails.push(g); continue }
      res.push('@@LAW|' + g + '|' + x.hash + '|' + x.status + '|' + x.crumb + '\n' + x.txt);
    } catch (e) { fails.push(g + ':' + e.message) }
  }
  const all = res.join('\n') + '\n';
  const ch = []; let s = 0;
  while (s < all.length) { let e = s + 47000; if (e >= all.length) e = all.length; else { e = all.lastIndexOf('\n', e) + 1; if (e <= s) e = s + 47000 } ch.push(all.slice(s, e)); s = e }
  window.__ch = ch; window.__fails = fails;
  return { laws: res.length, chars: all.length, chunks: ch.length, fails };
};
window.__show = k => { const pre = document.createElement('pre'); pre.textContent = window.__ch[k] + '\n@@END\n' + 'حشو نص للتعبئة فقط\n'.repeat(2600); document.body.innerHTML = ''; document.body.appendChild(pre); return window.__ch.length };
