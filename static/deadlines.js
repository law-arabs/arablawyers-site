/* حاسبة المهل النظامية (/tools/deadlines). القواعد من content/deadlines.json عبر الصفحة نفسها، والحساب كله في المتصفح.
   يوم الإعلان أو بدء الموعد لا يُحسب (المادة 22 من نظام المرافعات الشرعية)، والسنوات والأشهر بالتقويم الهجري (أم القرى). */
(function () {
  'use strict';
  var F = document.getElementById('dlf'); if (!F) return;
  var $ = function (i) { return document.getElementById(i); }, C = window.CalcTools;
  var R = {}; JSON.parse($('dl-data').textContent).forEach(function (r) { R[r.id] = r; });
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var DAY = 864e5, parse = function (v) { return /^\d{4}-\d{2}-\d{2}$/.test(v || '') ? new Date(v + 'T00:00:00Z') : null; }, iso = function (d) { return d.toISOString().slice(0, 10); }, plus = function (d, n) { return new Date(+d + n * DAY); };
  function fmt(d) {
    var o = { year: 'numeric', month: 'long', day: 'numeric', timeZone: 'UTC' };
    var g = new Intl.DateTimeFormat('ar-SA-u-ca-gregory-nu-latn', Object.assign({ weekday: 'long' }, o)).format(d), h = new Intl.DateTimeFormat('ar-SA-u-ca-islamic-umalqura-nu-latn', o).format(d);
    return g + 'م (الموافق ' + h + ')';
  }
  // العطل التي أدخلها المستخدم: من تاريخ إلى تاريخ
  function hols() { return Array.prototype.map.call($('dlhol').querySelectorAll('.hr'), function (r) { var i = r.querySelectorAll('input'), a = parse(i[0].value), b = parse(i[1].value) || a; return a && b >= a ? [a, b] : null; }).filter(Boolean); }
  function off(d, H) { var w = d.getUTCDay(); return w === 5 || w === 6 || H.some(function (h) { return d >= h[0] && d <= h[1]; }); }
  function hijri(d, m) {
    var h = C.g2h(d), t = h.y * 12 + (h.m - 1) + m, y = Math.floor(t / 12), mo = t % 12 + 1;
    return C.h2g(y, mo, h.d) || C.h2g(y, mo, 29); // إذا كان الشهر تسعة وعشرين يومًا
  }
  function add(d, s, H) {
    if (s.unit === 'day') return plus(d, s.n);
    if (s.unit === 'workday') { var n = 0, x = d; while (n < s.n) { x = plus(x, 1); if (!off(x, H)) n++; } return x; }
    return hijri(d, s.unit === 'hyear' ? s.n * 12 : s.n);
  }
  function compute(r, start, asks, H) {
    var prev = null, out = [];
    r.steps.forEach(function (s, i) {
      var from = i === 0 || s.same ? start : (asks[i] || prev);
      if (!from) return;
      // رفض التظلم بعد انتهاء مدة البت لا يمدّ الموعد: يبدأ من أسبق التاريخين
      if (i > 0 && !s.same && prev && out[i - 1].s.kind === 'done' && prev < from) from = prev;
      var e = add(from, s, H), ext = null;
      if (s.kind !== 'done' && s.unit === 'day' && off(e, H)) { ext = e; while (off(ext, H)) ext = plus(ext, 1); }
      out.push({ s: s, from: from, end: e, ext: ext, assumed: i > 0 && !s.same && !asks[i], spec: i > 0 && !s.same && !asks[i] && (out[i - 1].s.kind !== 'done' || out[i - 1].spec) }); prev = e;
    });
    return out;
  }
  var UN = { day: 'يومًا', workday: 'أيام عمل', hmonth: 'شهرًا هجريًا', hyear: 'سنوات هجرية' };
  function span(s) { return s.unit === 'day' ? (s.n <= 10 ? s.n + ' أيام' : s.n + ' يومًا') : s.unit === 'hyear' && s.n === 1 ? 'سنة هجرية' : s.n + ' ' + UN[s.unit]; }
  var url = function (s) { return s.u; };
  var last = null;

  function fields() {
    var r = R[$('dlr').value]; $('dlask').innerHTML = ''; $('dlout').hidden = true; last = null;
    $('dlfrom').textContent = r ? r.from : 'تاريخ بدء المهلة'; if (!r) return;
    $('dlask').innerHTML = r.steps.map(function (s, i) { return s.ask ? '<label>' + esc(s.ask) + '<input type="date" id="dla' + i + '"><small>اختياري. إن تركته حُسبت الخطوة من آخر الخطوة السابقة.</small></label>' : ''; }).join('');
    C.initDates();
  }
  $('dlr').addEventListener('change', fields);
  $('dlhadd').addEventListener('click', function () {
    var d = document.createElement('div'); d.className = 'hr row2'; d.innerHTML = '<label>أول يوم في العطلة<input type="date"></label><label>آخر يوم فيها<input type="date"></label><button type="button" class="sec hx">حذف العطلة</button>';
    $('dlhol').appendChild(d); d.querySelector('.hx').onclick = function () { d.remove(); }; C.initDates();
  });

  function body() {
    var r = last.r, H = '';
    H += '<p class="big">' + esc(r.t) + '</p><p>' + esc(r.from) + ': ' + esc(fmt(last.start)) + '</p><ol class="dl-st">';
    last.out.forEach(function (o) {
      var s = o.s, left = Math.round((+o.end - +parse(iso(new Date(Date.now() + 3 * 36e5)))) / DAY);
      H += '<li><b>' + esc(s.t) + ':</b> <strong>' + esc(fmt(o.end)) + '</strong>' + (s.kind === 'done' ? '' : ' <em>' + (left < 0 ? 'انقضى' : left === 0 ? 'اليوم' : left === 1 ? 'غدًا' : left === 2 ? 'بعد يومين' : 'بعد ' + left + (left <= 10 ? ' أيام' : ' يومًا')) + '</em>') +
        '<br><small>' + span(s) + ' من ' + esc(fmt(o.from)) + (o.spec ? ' (تقديري، بافتراض أن الخطوة السابقة تمت في آخر يومها)' : '') + '، وفق <a href="' + esc(url(s)) + '">' + esc(s.a) + '</a>.</small>' +
        (o.ext ? '<br><small class="warn">يوافق عطلة، فيمتد إلى أول يوم عمل بعدها (' + esc(fmt(o.ext)) + ') متى انطبقت المادة (22) من نظام المرافعات الشرعية. والأحوط الإيداع قبل العطلة.</small>' : '') + '</li>';
    });
    H += '</ol>' + (r.note ? '<p>' + esc(r.note) + '</p>' : '') + '<p class="warn"><b>نتيجة للاسترشاد وليست استشارة قانونية.</b> اقرأ نص المادة وتحقق من تعديلاتها قبل الاعتماد على الموعد. وتحقق من تاريخ بدء المهلة من صك الحكم أو محضر التبليغ نفسه، فالخطأ فيه يغيّر النتيجة كلها. ولم تُحسب العطل الرسمية إلا الجمعة والسبت وما أدخلته أنت.</p>';
    return H;
  }
  $('dlgo').addEventListener('click', function () {
    var r = R[$('dlr').value], st = parse($('dls').value), box = $('dlout'); box.hidden = false;
    if (!r || !st) { last = null; box.innerHTML = '<p>اختر الإجراء، واكتب ' + esc(r ? r.from : 'تاريخ بدء المهلة') + '.</p>'; return; }
    var asks = {}; r.steps.forEach(function (s, i) { if (s.ask) asks[i] = parse($('dla' + i).value); });
    var bad = Object.keys(asks).some(function (k) { return asks[k] && asks[k] < st; }); if (bad) { last = null; box.innerHTML = '<p>أحد التواريخ أسبق من تاريخ بدء المهلة، فراجعها.</p>'; return; }
    last = { r: r, start: st, out: compute(r, st, asks, hols()) };
    box.innerHTML = body() + '<div class="ct-bar"><button type="button" data-d="case">📁 احفظه في ملف قضية</button><button type="button" data-d="ics">📅 أضفه إلى التقويم</button><button type="button" data-d="print">🖨 طباعة</button></div>';
    box.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  });
  function list() { return last.out.filter(function (o) { return o.s.kind !== 'done' && !o.spec; }) // لا يُحفظ موعد مبني على تاريخ مفترض
    .map(function (o) { return { title: o.s.t + ' (' + last.r.t + ')', date: iso(o.end), basis: span(o.s) + ' من ' + fmt(o.from) + '، ' + o.s.a + '. موعد استرشادي، فتحقق منه.', url: '/tools/deadlines' }; }); }
  function desk(fn) {
    if (!window.ALCTX) return C.toast('الحفظ غير متاح الآن.');
    ALCTX.need('سجّل دخولك لحفظ الموعد', function () { if (window.ALDESK && ALDESK.isReady()) fn(); else document.addEventListener('al-desk', fn, { once: true }); });
  }
  $('dlout').addEventListener('click', function (e) {
    var k = e.target.getAttribute && e.target.getAttribute('data-d'); if (!k || !last) return;
    if (k === 'print') return C.print({ title: 'حساب مهلة نظامية', body: body(), url: location.href.split('#')[0], disclaimer: 'حساب إرشادي، والعبرة بالنص النظامي النافذ وبتاريخ التبليغ الثابت في أوراق القضية.' });
    var l = list();
    if (k === 'ics') return desk(function () { ALDESK.ics(l); });
    // مواعيد متتابعة تُعرض واحدًا بعد الآخر، ويبدأ بأقرب موعد لم ينقض
    desk(function () { var t = iso(new Date(Date.now() + 3 * 36e5)), q = l.filter(function (d) { return d.date >= t; }); if (!q.length) q = l.slice(-1); (function nx() { var d = q.shift(); if (d) ALDESK.deadline(d, nx); })(); });
  });
  var m = /[?&]r=([\w-]+)/.exec(location.search); if (m && R[m[1]]) $('dlr').value = m[1];
  fields();
  window.ALDL = { compute: compute, rules: R, iso: iso, parse: parse };
})();
