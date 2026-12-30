// قسم الأوامر والتعاميم: تصفية بالنوع والجهة والموضوع والرقم والسنة ونوع الملف، من /orders/index.json
(function () {
  var ol = document.getElementById('ol'); if (!ol) return;
  var $ = function (i) { return document.getElementById(i); };
  var q = $('oq'), iss = $('oi'), tp = $('op'), num = $('on'), yr = $('oy'), vl = $('ov'), fl = $('of'), cnt = $('oc'), more = $('om');
  var chips = [].slice.call(document.querySelectorAll('.ofilt .chip')), typ = '', D = [], R = [], shown = 0, STEP = 40;
  var nz = function (s) { return (s || '').replace(/[ً-ْـ]/g, '').replace(/[أإآ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي').replace(/\s+/g, ' ').toLowerCase(); };
  var nn = function (s) { return (s || '').replace(/[\s()]/g, '').replace(/[٠-٩]/g, function (d) { return '٠١٢٣٤٥٦٧٨٩'.indexOf(d); }); };
  var esc = function (s) { return (s || '').replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var hd = function (h) { var p = (h || '').split('-'); return p.length === 3 ? (+p[2]) + '/' + (+p[1]) + '/' + p[0] + 'هـ' : ''; };
  function li(d) {
    return '<li><a href="/orders/' + d.u + '"><b>' + esc(d.s) + '</b></a><span class="om">' + esc(d.t) + (d.n ? ' رقم ' + esc(d.n) : '') +
      (d.i ? ' · ' + esc(d.i) : '') + ' · ' + hd(d.h) + (d.p.length ? ' · ' + esc(d.p.join('، ')) : '') + (d.v ? ' · ' + esc(d.v) : '') + '</span></li>';
  }
  function page() { ol.insertAdjacentHTML('beforeend', R.slice(shown, shown + STEP).map(li).join('')); shown = Math.min(R.length, shown + STEP); more.hidden = shown >= R.length; }
  function sync() {
    var p = new URLSearchParams();
    [['type', typ], ['q', q.value], ['issuer', iss.value], ['topic', tp.value], ['no', num.value], ['y', yr.value], ['v', vl.value], ['f', fl.value]].forEach(function (x) { if (x[1]) p.set(x[0], x[1]); });
    history.replaceState(null, '', location.pathname + (p.toString() ? '?' + p : ''));
  }
  function run() {
    var t = nz(q.value.trim()), i = nz(iss.value.trim()), n = nn(num.value.trim());
    R = D.filter(function (d) {
      return (!typ || d.t === typ) && (!tp.value || d.p.indexOf(tp.value) > -1) && (!yr.value || d.h.slice(0, 4) === yr.value) &&
        (!fl.value || d.f === fl.value) && (!vl.value || (d.v || 'غير محدد') === vl.value || (vl.value === 'سارية' && d.v === 'سارية جزئيًا')) && (!i || nz(d.i).indexOf(i) > -1) && (!n || nn(d.n).indexOf(n) > -1) && (!t || nz(d.s).indexOf(t) > -1);
    });
    ol.innerHTML = ''; shown = 0; page();
    cnt.textContent = 'النتائج: ' + R.length.toLocaleString('ar-SA'); sync();
  }
  function setType(v) { typ = v; chips.forEach(function (x) { var on = x.dataset.t === v; x.classList.toggle('on', on); x.setAttribute('aria-pressed', on); }); }
  chips.forEach(function (b) { b.addEventListener('click', function () { setType(b.dataset.t); run(); }); });
  [q, iss, num].forEach(function (e) { e.addEventListener('input', run); });
  [tp, yr, vl, fl].forEach(function (e) { e.addEventListener('change', run); });
  more.addEventListener('click', page);
  fetch('/orders/index.json').then(function (r) { return r.json(); }).then(function (d) {
    D = d; var p = new URLSearchParams(location.search);
    setType(p.get('type') || ''); q.value = p.get('q') || ''; iss.value = p.get('issuer') || ''; tp.value = p.get('topic') || '';
    num.value = p.get('no') || ''; yr.value = p.get('y') || ''; vl.value = p.get('v') || ''; fl.value = p.get('f') || ''; run();
  });
})();
