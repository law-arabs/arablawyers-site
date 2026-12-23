// مشاريع الأنظمة: الحالة تُحسب بتاريخ اليوم في المتصفح، وتصفية بالاسم والجهة
(function () {
  var L = document.getElementById('pjl'); if (!L) return;
  var items = [].slice.call(L.querySelectorAll('.pj')), q = document.getElementById('pq'), ie = document.getElementById('pi'), c = document.getElementById('pc');
  var chips = [].slice.call(document.querySelectorAll('.ofilt .chip')), st = '';
  var today = new Date().toISOString().slice(0, 10), open = 0;
  var LBL = { open: 'مفتوح للمرئيات', closed: 'انتهى الاستطلاع' };
  items.forEach(function (li) {
    var e = li.dataset.e; if (!e) return;
    var s = e >= today ? 'open' : 'closed'; li.dataset.s = s; if (s === 'open') open++;
    var b = li.querySelector('.pst'); b.className = 'pst ' + s; b.textContent = LBL[s];
    if (s === 'open') { var d = Math.round((new Date(e) - new Date(today)) / 864e5); b.textContent += d === 0 ? ' (اليوم آخر موعد)' : ' (باقي ' + d + ' يومًا)'; }
  });
  var no = document.getElementById('pno'); if (no) no.textContent = open;
  var nz = function (s) { return (s || '').replace(/[ً-ْـ]/g, '').replace(/[أإآ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي').toLowerCase(); };
  function run() {
    var t = nz(q.value.trim()), i = nz(ie.value.trim()), n = 0;
    items.forEach(function (li) {
      var ok = (!st || (st === 'issued' ? li.dataset.iss === '1' : li.dataset.s === st)) && (!t || nz(li.dataset.q).indexOf(t) > -1) && (!i || nz(li.dataset.i).indexOf(i) > -1);
      li.hidden = !ok; if (ok) n++;
    });
    c.textContent = 'النتائج: ' + n.toLocaleString('ar-SA');
  }
  chips.forEach(function (b) { b.addEventListener('click', function () { st = b.dataset.s; chips.forEach(function (x) { x.classList.toggle('on', x === b); x.setAttribute('aria-pressed', x === b); }); run(); }); });
  q.addEventListener('input', run); ie.addEventListener('input', run);
  if (location.hash === '#open') { chips[1].click(); } else run();
})();
