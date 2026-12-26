// فهرس التعاميم: تصفية بالجهة والحالة والنطاق والرقم والسنة، من /circulars/index.json
(function () {
  var ol = document.getElementById('cl'); if (!ol) return;
  var $ = function (i) { return document.getElementById(i); };
  var q = $('cq'), st = $('cs'), sc = $('cx'), num = $('cn'), yr = $('cy'), cnt = $('cc'), more = $('cm');
  var chips = [].slice.call(document.querySelectorAll('.ofilt .chip')), iss = '', D = [], R = [], shown = 0, STEP = 40;
  var nz = function (s) { return (s || '').replace(/[\u064B-\u0652\u0640]/g, '').replace(/[أإآ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي').replace(/\s+/g, ' ').toLowerCase(); };
  var dg = function (s) { return (s || '').replace(/[٠-٩]/g, function (d) { return '٠١٢٣٤٥٦٧٨٩'.indexOf(d); }).replace(/\s+/g, ''); };
  var esc = function (s) { return (s || '').replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  function li(d) {
    var ext = d.u && d.u.charAt(0) !== '/', t = '<b>' + esc(d.t) + '</b>';
    return '<li>' + (d.u ? '<a href="' + esc(d.u) + '"' + (ext ? ' rel="noopener" target="_blank"' : '') + '>' + t + '</a>' : t) +
      '<span class="om">' + esc(d.m) + (d.s ? ' <span class="pst ' + (d.s === 'نافذ' ? 'open' : 'closed') + '">' + esc(d.s) + '</span>' : '') + '</span></li>';
  }
  function page() { ol.insertAdjacentHTML('beforeend', R.slice(shown, shown + STEP).map(li).join('')); shown = Math.min(R.length, shown + STEP); more.hidden = shown >= R.length; }
  function sync() {
    var p = new URLSearchParams();
    [['iss', iss], ['q', q.value], ['st', st.value], ['x', sc.value], ['no', num.value], ['y', yr.value]].forEach(function (x) { if (x[1]) p.set(x[0], x[1]); });
    history.replaceState(null, '', location.pathname + (p.toString() ? '?' + p : ''));
  }
  function run() {
    var t = nz(q.value.trim()).split(' ').filter(Boolean), n = dg(num.value);
    R = D.filter(function (d) {
      return (!iss || d.i === iss) && (!st.value || d.s === st.value) && (!sc.value || d.x.indexOf(sc.value) > -1) && (!yr.value || d.y === yr.value) &&
        (!n || dg(d.n).indexOf(n) > -1) && t.every(function (w) { return d.z.indexOf(w) > -1; });
    });
    ol.innerHTML = ''; shown = 0; page();
    cnt.textContent = R.length ? 'النتائج: ' + R.length.toLocaleString('ar-SA') : 'لا نتائج بهذه التصفية.'; sync();
  }
  function setIss(v) { iss = v; chips.forEach(function (x) { var on = x.dataset.t === v; x.classList.toggle('on', on); x.setAttribute('aria-pressed', on); }); }
  chips.forEach(function (b) { b.addEventListener('click', function () { setIss(b.dataset.t); run(); }); });
  [q, num].forEach(function (e) { e.addEventListener('input', run); });
  [st, sc, yr].forEach(function (e) { e.addEventListener('change', run); });
  more.addEventListener('click', page);
  fetch('/circulars/index.json').then(function (r) { return r.json(); }).then(function (d) {
    D = d; D.forEach(function (x) { x.z = nz(x.t + ' ' + x.x.join(' ') + ' ' + x.i); });
    var p = new URLSearchParams(location.search);
    setIss(p.get('iss') || ''); q.value = p.get('q') || ''; st.value = p.get('st') || ''; sc.value = p.get('x') || ''; num.value = p.get('no') || ''; yr.value = p.get('y') || ''; run();
  });
})();
