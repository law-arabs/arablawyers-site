// قسم /hukm/: التصفية بالنظام والمادة والموضوع والنتيجة والاستئناف والمحكمة والمدينة والسنة والرقم (الفهرس من tools/hukm.py)
(function () {
  var ol = document.getElementById('hx'); if (!ol) return;
  var $ = function (i) { return document.getElementById(i); };
  var F = { law: $('hl'), art: $('ha'), topic: $('hp'), res: $('hr'), app: $('hs'), court: $('ho'), city: $('hy'), y: $('hh'), no: $('hn') };
  var cnt = $('hc'), dist = $('hd'), more = $('hm'), J, R = [], shown = 0, STEP = 40, laws = {}, run0 = 0;
  var esc = function (s) { return String(s || '').replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var nn = function (s) { return (s || '').replace(/[٠-٩]/g, function (d) { return '٠١٢٣٤٥٦٧٨٩'.indexOf(d); }).replace(/\D/g, ''); };
  var fmt = function (n) { return n.toLocaleString('en-US'); };
  var K = 0, DT = 1, O = 2, Y = 3, RS = 4, A = 5, P = 6;
  // c: أُلغي وحُكم من جديد. والإلزام بعد رفض الدعوى تغيير لنتيجتها فلونه لون الإلغاء (كما في fate في tools/moj_full.py)
  function fate(j, a, r) { var f = J.f && J.f[j]; return f ? ' <span class="hks ' + (f[0] === 'c' && /بالإلزام$/.test(f[1]) && r !== 'إلزام' ? 'x' : f[0]) + '">' + esc(f[1]) + '</span>' : '<span class="om">الاستئناف: ' + esc(a) + '</span>'; }
  function li(i) {
    var d = J.d, o = J.o[d[O][i]], y = J.y[d[Y][i]], p = J.p[d[P][i]], a = J.a[d[A][i]], t = String(d[DT][i]), k = d[K][i];
    return '<li><a href="/hukm/' + k + '"><b>' + esc((o.indexOf('العليا') > -1 ? 'قرار ' : 'حكم ') + (o || 'محكمة غير مسماة في المصدر') + (y && o.indexOf(y) < 0 ? ' ب' + y : '') + (p ? ' في ' + p : '')) + '</b></a><span class="om">' +
      [/^\d/.test(k) ? 'رقم ' + k.split('-')[0] : '', t.length === 8 ? (+t.slice(6)) + '/' + (+t.slice(4, 6)) + '/' + t.slice(0, 4) + 'هـ' : '', J.r[d[RS][i]]].filter(Boolean).map(esc).join(' · ') + '</span>' + (a ? fate(d[A][i], a, J.r[d[RS][i]]) : '') + '</li>';
  }
  function page() { ol.insertAdjacentHTML('beforeend', R.slice(shown, shown + STEP).map(li).join('')); shown = Math.min(R.length, shown + STEP); more.hidden = shown >= R.length; }
  function sync() {
    var p = new URLSearchParams(); Object.keys(F).forEach(function (k) { if (F[k].value) p.set(k, F[k].value); });
    history.replaceState(null, '', location.pathname + (p.toString() ? '?' + p : ''));
  }
  function law(l) { return laws[l] = laws[l] || fetch('/hukm/c/' + l + '.json').then(function (r) { return r.json(); }).then(function (m) { Object.keys(m).forEach(function (n) { var s = 0; m[n] = m[n].map(function (x) { return s += x; }); }); return m; }); }
  // توزيع النتائج: كم حكمًا قضى بالإلزام وكم رُفض، وكم أُيّد في الاستئناف
  function spread(c, names) {
    var m = {}, n = 0; R.forEach(function (i) { var v = names[J.d[c][i]]; if (v && v.indexOf('غير مقروءة') < 0) { m[v] = (m[v] || 0) + 1; n++; } });
    return n < 10 ? '' : Object.keys(m).sort(function (a, b) { return m[b] - m[a]; }).slice(0, 4).map(function (k) { return esc(k) + ' ' + fmt(m[k]); }).join('، ');
  }
  function run() {
    F.art.disabled = !F.law.value; F.art.placeholder = F.law.value ? 'مثال: 1' : 'اختر النظام أولًا'; if (!F.law.value) F.art.value = '';
    var me = ++run0, n = nn(F.no.value), art = nn(F.art.value), id = function (k, l) { return F[k].value ? l.indexOf(F[k].value) : -1; };
    (F.law.value ? law(F.law.value) : Promise.resolve(null)).then(function (m) {
      if (me !== run0) return;
      var base = null, d = J.d;
      if (m) { if (art) base = m[art] || []; else { var s = {}; Object.keys(m).forEach(function (k) { m[k].forEach(function (i) { s[i] = 1; }); }); base = Object.keys(s).map(Number); } }
      else { base = []; for (var i = 0; i < d[K].length; i++) base.push(i); }
      var t = id('topic', J.p), r = id('res', J.r), a = F.app.value === '*' ? -2 : id('app', J.a), o = id('court', J.o), c = id('city', J.y), y = +F.y.value;
      R = base.filter(function (i) {
        return (t < 0 || d[P][i] === t) && (r < 0 || d[RS][i] === r) && (a === -1 || (a === -2 ? d[A][i] > 0 : d[A][i] === a)) && (o < 0 || d[O][i] === o) && (c < 0 || d[Y][i] === c) &&
          (!y || Math.floor(d[DT][i] / 10000) === y) && (!n || d[K][i].indexOf(n) > -1);
      });
      ol.innerHTML = ''; shown = 0; page();
      cnt.textContent = R.length ? 'النتائج: ' + fmt(R.length) : 'لا نتائج بهذه التصفية. جرّب البحث في النصوص أعلاه.';
      var x = spread(RS, J.r), z = spread(A, J.a);
      dist.innerHTML = [x && '<b>نتائج هذه الدعاوى:</b> ' + x, z && '<b>وفي الاستئناف:</b> ' + z].filter(Boolean).join('. ');
      sync();
    });
  }
  more.addEventListener('click', page);
  Object.keys(F).forEach(function (k) { F[k].addEventListener(F[k].tagName === 'SELECT' ? 'change' : 'input', run); });
  fetch('/hukm/index.json').then(function (r) { return r.json(); }).then(function (j) {
    J = j; var p = new URLSearchParams(location.search);
    Object.keys(F).forEach(function (k) { if (p.get(k)) F[k].value = p.get(k); });
    if (p.get('l')) [].forEach.call(F.law.options, function (o) { if (o.dataset.s === p.get('l')) o.selected = true; }); // رابط باسم ملف النظام من صفحة المادة
    run();
  });
})();
