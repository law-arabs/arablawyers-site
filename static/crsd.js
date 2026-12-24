// قرارات لجان الأوراق المالية: تصفية باللجنة والموضوع والنوع والنتيجة والرقم والسنة، من /crsd/index.json
(function () {
  var ol = document.getElementById('rl'); if (!ol) return;
  var $ = function (i) { return document.getElementById(i); };
  var q = $('rq'), sb = $('rs'), ty = $('rt'), ou = $('ro'), num = $('rn'), yr = $('ry'), cnt = $('rc'), more = $('rm'), L = { a: 'لجنة الاستئناف', r: 'لجنة الفصل' };
  var chips = [].slice.call(document.querySelectorAll('.ofilt .chip')), typ = '', D = [], R = [], shown = 0, STEP = 40;
  var nz = function (s) { return (s || '').replace(/[\u064B-\u0652\u0640]/g, '').replace(/[أإآ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي').replace(/\s+/g, ' ').toLowerCase(); };
  var nn = function (s) { return (s || '').replace(/[٠-٩]/g, function (d) { return '٠١٢٣٤٥٦٧٨٩'.indexOf(d); }).replace(/[^\d/]/g, ''); };
  var esc = function (s) { return (s || '').replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var hd = function (h) { var p = (h || '').split('-'); return p.length === 3 ? (+p[2]) + '/' + (+p[1]) + '/' + p[0] + 'هـ' : (h ? h + 'هـ' : ''); };
  function li(d) {
    return '<li><a href="/crsd/' + d.i + '"><b>' + esc(d.t) + '</b></a><span class="om">' +
      [L[d.k] + ' ' + d.n, hd(d.d), d.y, d.o].filter(Boolean).map(esc).join(' · ') + '</span></li>';
  }
  function page() { ol.insertAdjacentHTML('beforeend', R.slice(shown, shown + STEP).map(li).join('')); shown = Math.min(R.length, shown + STEP); more.hidden = shown >= R.length; }
  function sync() {
    var p = new URLSearchParams();
    [['c', typ], ['q', q.value], ['s', sb.value], ['t', ty.value], ['o', ou.value], ['no', num.value], ['y', yr.value]].forEach(function (x) { if (x[1]) p.set(x[0], x[1]); });
    history.replaceState(null, '', location.pathname + (p.toString() ? '?' + p : ''));
  }
  function run() {
    var t = nz(q.value.trim()).split(' ').filter(Boolean), n = nn(num.value);
    R = D.filter(function (d) {
      return (!typ || d.k === typ) && (!sb.value || d.t === sb.value) && (!ty.value || d.y === ty.value) && (!ou.value || d.o === ou.value) && (!yr.value || d.d.slice(0, 4) === yr.value) &&
        (!n || [d.n, d.c, d.e].some(function (v) { return nn(v).indexOf(n) === 0; })) && t.every(function (w) { return d.z.indexOf(w) > -1; });
    });
    ol.innerHTML = ''; shown = 0; page();
    cnt.textContent = R.length ? 'النتائج: ' + R.length.toLocaleString('ar-SA') : 'لا نتائج بهذه التصفية. جرّب البحث في النصوص أعلاه.'; sync();
  }
  function setType(v) { typ = v; chips.forEach(function (x) { var on = x.dataset.t === v; x.classList.toggle('on', on); x.setAttribute('aria-pressed', on); }); }
  chips.forEach(function (b) { b.addEventListener('click', function () { setType(b.dataset.t); run(); }); });
  [q, num].forEach(function (e) { e.addEventListener('input', run); });
  [sb, ty, ou, yr].forEach(function (e) { e.addEventListener('change', run); });
  more.addEventListener('click', page);
  fetch('/crsd/index.json').then(function (r) { return r.json(); }).then(function (d) {
    D = d; D.forEach(function (x) { x.z = nz(x.t + ' ' + x.y + ' ' + x.o); });
    var p = new URLSearchParams(location.search);
    setType(p.get('c') || ''); q.value = p.get('q') || ''; sb.value = p.get('s') || ''; ty.value = p.get('t') || ''; ou.value = p.get('o') || ''; num.value = p.get('no') || ''; yr.value = p.get('y') || ''; run();
  });
})();
