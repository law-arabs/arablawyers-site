// الأحكام بحسب النظام والمادة: /citing/?d=<ملف النظام>&art=<المادة>، من /citing/c/<رقم>.json
(function () {
  var $ = function (i) { return document.getElementById(i); }, sel = $('cd'), art = $('ca'), ol = $('cx'), cnt = $('cc'), more = $('cm');
  if (!sel) return;
  var home = ol.innerHTML, D = null, R = [], shown = 0, STEP = 40, tok = 0;
  var esc = function (s) { return String(s || '').replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var num = function (n) { return Number(n).toLocaleString('en-US'); };
  var slug = function () { var o = sel.options[sel.selectedIndex]; return o ? o.dataset.s || '' : ''; };
  function page() {
    ol.insertAdjacentHTML('beforeend', R.slice(shown, shown + STEP).map(function (i) { var r = D.r[i]; return '<li><a href="' + esc(r[0]) + '"><b>' + esc(r[1]) + '</b></a><span class="om">' + esc(r[2]) + '</span></li>'; }).join(''));
    shown = Math.min(R.length, shown + STEP); more.hidden = shown >= R.length;
  }
  function sync() {
    var p = new URLSearchParams(); if (slug()) { p.set('d', slug()); if (art.value) p.set('art', art.value); }
    history.replaceState(null, '', location.pathname + (p.toString() ? '?' + p : ''));
  }
  function run() {
    var a = art.value, h = D.h || {}, seen = {}, src = [];
    if (a === 'p') src = D.p; else if (a === 'g') src = D.g; else if (a) src = D.a[a] || []; else { Object.keys(D.a).forEach(function (n) { src = src.concat(D.a[n]); }); src = src.concat(D.g); }
    R = src.filter(function (i) { return seen[i] ? false : (seen[i] = 1); });
    if (!a) R.sort(function (x, y) { return x - y; });
    var t = '<b>' + (/^\d+$/.test(a) ? 'المادة (' + a + ') من ' : '') + '<a href="' + esc(D.u + (/^\d+$/.test(a) && D.u.indexOf('/saudi-laws/') === 0 ? '#a' + a : '')) + '">' + esc(D.t) + '</a></b>: ';
    t += R.length ? num(R.length) + ' من أحكام ديوان المظالم ولجان الأوراق المالية ومجموعات الأحكام' : 'لا أحكام في هذه الأقسام';
    var has = a ? h[a] : Object.keys(h).length;
    if (has) t += '. وفي أحكام المحاكم: <a href="/hukm/?l=' + encodeURIComponent(slug()) + (a ? '&amp;art=' + a : '') + '">' + (a ? num(h[a]) + ' حكمًا' : 'الأحكام المستندة إليه') + ' ←</a>';
    if (a === 'p') t += '. وهذه أحكام ذكرت نصًا سابقًا أو لم يتبين أي نسخة طبّقت، فلا يُفترض أن أرقام موادها هي أرقام النص المنشور هنا';
    cnt.innerHTML = t + '.'; ol.innerHTML = ''; shown = 0; page(); sync();
  }
  function load(a) {
    var me = ++tok;
    if (!sel.value) { D = null; art.disabled = true; art.innerHTML = '<option value="">كل المواد</option>'; ol.innerHTML = home; cnt.textContent = ''; more.hidden = true; sync(); return; }
    cnt.textContent = 'جارٍ التحميل…';
    fetch('/citing/c/' + sel.value + '.json').then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (j) {
      if (me !== tok) return;
      D = j; var k = {}; Object.keys(j.a).concat(Object.keys(j.h || {})).forEach(function (n) { k[n] = 1; });
      art.innerHTML = '<option value="">كل المواد</option>' + Object.keys(k).map(Number).sort(function (x, y) { return x - y; }).map(function (n) { return '<option value="' + n + '">المادة ' + n + ' (' + num((j.a[n] || []).length + ((j.h || {})[n] || 0)) + ')</option>'; }).join('') +
        (j.g.length ? '<option value="g">ذُكر بلا رقم مادة (' + num(j.g.length) + ')</option>' : '') + (j.p.length ? '<option value="p">نص سابق أو غير محدد (' + num(j.p.length) + ')</option>' : '');
      art.disabled = false; art.value = a || ''; if (art.selectedIndex < 0) art.value = ''; run();
    }).catch(function () { if (me === tok) cnt.textContent = 'تعذر التحميل. أعد المحاولة.'; });
  }
  function open(p) {
    var d = p.get('d'); if (!d) return;
    [].forEach.call(sel.options, function (o) { if (o.dataset.s === d) o.selected = true; });
    load(p.get('art'));
  }
  sel.addEventListener('change', function () { load(); }); art.addEventListener('change', run); more.addEventListener('click', page);
  open(new URLSearchParams(location.search));
})();
