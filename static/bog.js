// أحكام ديوان المظالم: بحث في العناوين وتصفية بنوع القضاء والباب والمجموعة، من /bog-ahkam/index.json
(function () {
  var ol = document.getElementById('gl'); if (!ol) return;
  var $ = function (i) { return document.getElementById(i); };
  var q = $('gq'), sb = $('gs'), co = $('gc'), cnt = $('gn'), more = $('gm'), chips = [].slice.call(document.querySelectorAll('.ofilt .chip')), typ = '', C = [], D = [], R = [], shown = 0, STEP = 40;
  var nz = function (s) { return (s || '').replace(/[\u064B-\u0652\u0640]/g, '').replace(/[أإآ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي').replace(/\s+/g, ' ').toLowerCase(); };
  var esc = function (s) { return (s || '').replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  function li(d) {
    var u = 'https://www.bog.gov.sa/knowledge-center/JudicialBlogs/' + d[6].split('#page=')[0].split('/').map(encodeURIComponent).join('/') + (d[6].split('#')[1] ? '#' + d[6].split('#')[1] : '');
    return '<li><a href="' + (d[7] ? '/bog/' + d[7] : esc(u) + '" rel="noopener" target="_blank') + '"><b>' + esc(d[0]) + '</b></a><span class="om">' +
      [d[7] ? 'النص الكامل' : 'الملف الرسمي PDF', d[3], C[d[1]], d[4] ? 'المجلد ' + d[4] : '', d[5] ? 'رقم ' + d[5] : ''].filter(Boolean).map(esc).join(' · ') + '</span></li>';
  }
  function page() { ol.insertAdjacentHTML('beforeend', R.slice(shown, shown + STEP).map(li).join('')); shown = Math.min(R.length, shown + STEP); more.hidden = shown >= R.length; }
  function run() {
    var t = nz(q.value.trim()).split(' ').filter(Boolean);
    R = D.filter(function (d) { return (!typ || d[2] === typ) && (!sb.value || d[3] === sb.value) && (!co.value || d[1] === +co.value) && t.every(function (w) { return d[8].indexOf(w) > -1; }); });
    ol.innerHTML = ''; shown = 0; page();
    cnt.textContent = R.length ? 'النتائج: ' + R.length.toLocaleString('en') : 'لا نتائج. جرّب كلمة أخرى أو أزل التصفية.';
    var p = new URLSearchParams();
    [['b', typ], ['q', q.value], ['s', sb.value], ['c', co.value]].forEach(function (x) { if (x[1]) p.set(x[0], x[1]); });
    history.replaceState(null, '', location.pathname + (p.toString() ? '?' + p : ''));
  }
  function tab(v) { typ = v; chips.forEach(function (c) { var on = c.dataset.t === v; c.classList.toggle('on', on); c.setAttribute('aria-pressed', on); }); }
  var P = new URLSearchParams(location.search), timer;
  q.value = P.get('q') || ''; sb.value = P.get('s') || ''; co.value = P.get('c') || ''; tab(P.get('b') || '');
  fetch('/bog-ahkam/index.json').then(function (r) { return r.json(); }).then(function (J) {
    C = J.c; D = J.i; D.forEach(function (d) { d[8] = nz(d[0] + ' ' + d[3]); }); run();
    chips.forEach(function (c) { c.addEventListener('click', function () { tab(c.dataset.t); run(); }); });
    q.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(run, 150); });
    [sb, co].forEach(function (e) { e.addEventListener('change', run); });
    more.addEventListener('click', page);
  }).catch(function () { cnt.textContent = 'تعذر تحميل الفهرس. المجموعات في القائمة أدناه.'; });
})();
