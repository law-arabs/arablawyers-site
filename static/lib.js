// تصفية مكتبة الأنظمة: بالاسم ونوع الوثيقة، مع إخفاء المجالات الفارغة
(function () {
  var q = document.getElementById('lf'), cnt = document.getElementById('lfc');
  if (!q) return;
  var sv = document.getElementById('lv');
  var tabs = [].slice.call(document.querySelectorAll('.ktabs .chip')), kind = '';
  var nz = function (s) { return (s || '').replace(/[ً-ْـ]/g, '').replace(/[أإآ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي').toLowerCase(); };
  var cards = [].slice.call(document.querySelectorAll('.lfold .law-c'));
  function run() {
    var t = nz(q.value.trim()), shown = 0;
    cards.forEach(function (c) {
      var ok = (!kind || c.dataset.k === kind) && (!sv.value || c.dataset.v === sv.value) && (!t || nz(c.dataset.t).indexOf(t) > -1);
      c.hidden = !ok; if (ok) shown++;
    });
    [].forEach.call(document.querySelectorAll('.lfold'), function (s) {
      var n = s.querySelectorAll('.law-c:not([hidden])').length;
      s.hidden = !n;
      var sm = s.querySelector('h2 small'); if (sm) sm.textContent = '(' + n + ')';
    });
    cnt.textContent = (t || kind || sv.value) ? ('النتائج: ' + shown) : '';
  }
  tabs.forEach(function (b) {
    b.addEventListener('click', function () {
      tabs.forEach(function (x) { x.classList.toggle('on', x === b); x.setAttribute('aria-pressed', x === b); });
      kind = b.dataset.k; run();
    });
  });
  q.addEventListener('input', run);
  sv.addEventListener('change', run);
  if (sv.value) run();  // يستعيد المتصفح الاختيار عند الرجوع
})();
