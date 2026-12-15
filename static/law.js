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
