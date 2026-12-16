/* صفحة النظام: البحث في النص، والانتقال إلى رقم المادة، ونسخ رابط المادة — كبسولات قانونية */
(function () {
  'use strict';
  var law = document.querySelector('.law'); if (!law) return;
  var arts = Array.prototype.slice.call(law.querySelectorAll('.law-art')), heads = law.querySelectorAll('h2,.chap');
  var q = document.getElementById('lq'), n = document.getElementById('ln'), cnt = document.getElementById('lcnt');
  var norm = function (s) { return (s || '').replace(/[ً-ْـ]/g, '').replace(/[أإآ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي'); };
  var idx = arts.map(function (a) { return norm(a.textContent); });
  function unmark() { Array.prototype.forEach.call(law.querySelectorAll('mark.lq'), function (m) { m.replaceWith(document.createTextNode(m.textContent)); }); law.normalize(); }
  function mark(el, w) {
    var tw = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), nodes = [], t;
    while ((t = tw.nextNode())) nodes.push(t);
    nodes.forEach(function (node) {
      var s = node.nodeValue, ns = norm(s);
      if (ns.length !== s.length) return; // لا تظليل إذا اختلف الطول بعد حذف التشكيل
      var i = ns.indexOf(w); if (i < 0) return;
      var r = document.createRange(); r.setStart(node, i); r.setEnd(node, i + w.length);
      var m = document.createElement('mark'); m.className = 'lq'; try { r.surroundContents(m); } catch (e) {}
    });
  }
  var timer;
  function run() {
    unmark();
    var v = norm(q.value.trim());
    if (v.length < 2) { arts.forEach(function (a) { a.hidden = false; }); Array.prototype.forEach.call(heads, function (h) { h.hidden = false; }); cnt.textContent = ''; return; }
    var words = v.split(/\s+/), hits = 0;
    arts.forEach(function (a, i) { var ok = words.every(function (w) { return idx[i].indexOf(w) > -1; }); a.hidden = !ok; if (ok) { hits++; if (hits <= 60) words.forEach(function (w) { mark(a, w); }); } });
    Array.prototype.forEach.call(heads, function (h) { h.hidden = true; });
    cnt.textContent = hits ? 'عدد المواد المطابقة: ' + hits : 'لا توجد مادة مطابقة';
  }
  q.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(run, 200); });
  function go() {
    var a = document.getElementById('a' + parseInt(n.value, 10));
    if (!a) { cnt.textContent = 'لا توجد مادة بهذا الرقم في النص المعروض'; return; }
    if (q.value) { q.value = ''; run(); }
    history.replaceState(null, '', '#' + a.id); a.scrollIntoView({ behavior: 'smooth', block: 'start' });
    a.classList.add('flash'); setTimeout(function () { a.classList.remove('flash'); }, 1600);
  }
  document.getElementById('lgo').addEventListener('click', go);
  n.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); go(); } });
  // نسخ رابط المادة
  law.addEventListener('click', function (e) {
    var b = e.target.closest('.cpa'); if (!b) return;
    var url = location.origin + location.pathname + '#' + b.closest('.law-art').id;
    var ok = function () { b.textContent = 'نُسخ ✓'; setTimeout(function () { b.textContent = 'نسخ الرابط'; }, 1500); };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(url).then(ok, function () { prompt('انسخ الرابط:', url); });
    else prompt('انسخ الرابط:', url);
  });
  arts.forEach(function (a) { var h = a.querySelector('.ah'); if (h) { var b = document.createElement('button'); b.type = 'button'; b.className = 'cpa'; b.textContent = 'نسخ الرابط'; h.appendChild(b); } });
})();

/* الطباعة: النظام كاملًا، أو مادة واحدة مع اسم النظام وتعديلاتها ومصدرها */
(function () {
  'use strict';
  var law = document.querySelector('.law'); if (!law) return;
  var h1 = document.querySelector('main h1'), title = h1 ? h1.textContent.trim() : document.title;
  var srcA = document.querySelector('.lstat a[href^="http"]') || Array.prototype.filter.call(document.querySelectorAll('main a[href^="http"]'), function (a) { return /النص الرسمي/.test(a.textContent); })[0];
  var srcName = srcA ? srcA.textContent.trim() : '', srcUrl = srcA ? srcA.href : '';
  var ico = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><path d="M6 9V3h12v6M6 18H4a1 1 0 0 1-1-1v-6a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v6a1 1 0 0 1-1 1h-2"/><path d="M6 14h12v7H6z"/></svg>';
  var today = new Date().toLocaleDateString('ar-SA-u-ca-gregory', { year: 'numeric', month: 'long', day: 'numeric' });
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function frame(sub, url) {
    var h = document.createElement('div'); h.className = 'pr-head';
    h.innerHTML = '<div class="pr-band"><img src="/static/img/logo-104.png" alt="" width="52" height="52"><div class="pr-brand"><b>كبسولات قانونية</b><span>المحامون العرب · مكتبة الأنظمة</span></div><div class="pr-url">arablawyers.xyz</div></div>' +
      '<div class="pr-t"><b>' + esc(title) + '</b>' + (sub ? '<small>' + esc(sub) + '</small>' : '') + '</div>';
    var f = document.createElement('div'); f.className = 'pr-foot';
    f.innerHTML = '<div class="pr-fb"><img src="/static/img/logo-104.png" alt="" width="26" height="26"><b>كبسولات قانونية</b><span>arablawyers.xyz</span></div><p>' + (srcName ? 'المصدر: ' + esc(srcName) + (srcUrl ? ' — ' + esc(srcUrl) : '') + '<br>' : '') +
      'طُبع من ' + esc(decodeURI(url)) + ' بتاريخ ' + esc(today) + '.<br>نص منقول للاطلاع والتوعية؛ والمرجع في النص النافذ وتعديلاته هيئة الخبراء بمجلس الوزراء.</p>';
    return [h, f];
  }
  // one: مادة واحدة، أو مصفوفة مواد (نطاق) مع عنوانها sub
  function doPrint(one, sub) {
    var q = document.getElementById('lq');
    if (q && q.value) { q.value = ''; q.dispatchEvent(new Event('input')); }
    var hidden = [];
    Array.prototype.forEach.call(law.querySelectorAll('[hidden]'), function (e) { hidden.push(e); e.hidden = false; });
    var list = one ? (one.length !== undefined ? one : [one]) : null;
    var url = location.origin + location.pathname + (list ? '#' + list[0].id : ''), fr, lab;
    if (list) {
      lab = sub || (list[0].querySelector('.ah a') || {}).textContent || '';
      fr = frame(lab, url);
      list.forEach(function (e) { e.classList.add('pr-on'); }); document.body.classList.add('pr-one');
    } else {
      fr = frame('', url); document.body.classList.add('pr-law');
    }
    var main = document.querySelector('main'); main.insertBefore(fr[0], main.firstChild); main.appendChild(fr[1]);
    var t0 = document.title; document.title = list ? title + ' - ' + lab : title;
    var done = function () {
      fr[0].remove(); fr[1].remove(); document.title = t0;
      document.body.classList.remove('pr-one', 'pr-law'); if (list) list.forEach(function (e) { e.classList.remove('pr-on'); });
      hidden.forEach(function (e) { e.hidden = true; });
      window.removeEventListener('afterprint', done);
    };
    window.addEventListener('afterprint', done);
    setTimeout(function () { window.print(); if (!('onafterprint' in window)) setTimeout(done, 500); }, 50);
  }
  // زر طباعة النظام كاملًا: أعلى النص وفي شريط البحث
  var bar = document.querySelector('.lawbar');
  var all = document.createElement('button'); all.type = 'button'; all.className = 'prl'; all.innerHTML = ico + ' طباعة النظام كاملًا';
  all.addEventListener('click', function () { doPrint(null); });
  if (bar) bar.appendChild(all);
  var info = document.querySelector('ul.info');
  if (info) {
    var w = document.createElement('div'); w.className = 'prw';
    var top = all.cloneNode(true); top.addEventListener('click', function () { doPrint(null); });
    var r = document.createElement('div'); r.className = 'prr';
    r.innerHTML = '<span>أو طباعة من المادة</span><input type="number" min="1" inputmode="numeric" aria-label="من المادة"><span>إلى المادة</span><input type="number" min="1" inputmode="numeric" aria-label="إلى المادة"><button type="button">' + ico + ' طباعة المواد</button><small aria-live="polite"></small>';
    var ins = r.querySelectorAll('input'), msg = r.querySelector('small'), arts = Array.prototype.slice.call(law.querySelectorAll('.law-art'));
    var go = function () {
      var x = parseInt(ins[0].value, 10), y = parseInt(ins[1].value, 10) || x;
      if (!x) { msg.textContent = 'اكتب رقم المادة الأولى.'; ins[0].focus(); return; }
      if (y < x) { var t = x; x = y; y = t; }
      var ex = document.getElementById('a' + x), ey = document.getElementById('a' + y);
      if (!ex || !ey) { msg.textContent = 'المادة (' + (!ex ? x : y) + ') غير موجودة في هذا النظام.'; return; }
      var i = arts.indexOf(ex), j = arts.lastIndexOf(ey);
      if (i < 0 || j < i) { msg.textContent = 'تعذّر تحديد النطاق.'; return; }
      msg.textContent = '';
      doPrint(arts.slice(i, j + 1), x === y ? 'المادة (' + x + ')' : 'المواد من (' + x + ') إلى (' + y + ')');
    };
    r.querySelector('button').addEventListener('click', go);
    Array.prototype.forEach.call(ins, function (e) { e.addEventListener('keydown', function (k) { if (k.key === 'Enter') go(); }); });
    w.appendChild(top); w.appendChild(r);
    info.parentNode.insertBefore(w, info.nextSibling);
  }
  // زر طباعة لكل مادة
  Array.prototype.forEach.call(law.querySelectorAll('.law-art'), function (a) {
    var h = a.querySelector('.ah'); if (!h) return;
    var b = document.createElement('button'); b.type = 'button'; b.className = 'pra'; b.title = 'طباعة هذه المادة'; b.innerHTML = ico + ' طباعة';
    h.appendChild(b);
  });
  law.addEventListener('click', function (e) { var b = e.target.closest('.pra'); if (b) doPrint(b.closest('.law-art')); });
})();
// النص المحدَّث / النص الأصلي قبل التعديلات
(function () {
  var b = document.querySelector('.vtog'), law = document.querySelector('.law');
  if (!b || !law) return;
  b.addEventListener('click', function () {
    var on = law.classList.toggle('orig');
    b.setAttribute('aria-pressed', on ? 'true' : 'false');
    b.textContent = on ? 'عرض النص المحدَّث بعد التعديلات' : 'عرض النص الأصلي قبل التعديلات';
  });
})();
