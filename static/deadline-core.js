/* حساب المهل النظامية: نواة واحدة لحاسبة المهل (/tools/deadlines، static/deadlines.js) وبرنامج المكتب (static/office-pro.js).
   القواعد نفسها في content/deadlines.json. يوم الإعلان أو بدء الموعد لا يُحسب (المادة 22 من نظام المرافعات الشرعية)، والسنوات والأشهر بالتقويم الهجري (أم القرى).
   التواريخ كلها منتصف الليل بالتوقيت العالمي. الاختبار: tools/tests/office.lib.test.js */
(function (root) {
  'use strict';
  var DAY = 864e5, HF = null;
  try { HF = new Intl.DateTimeFormat('en-u-ca-islamic-umalqura-nu-latn', { year: 'numeric', month: 'numeric', day: 'numeric', timeZone: 'UTC' }); } catch (e) {}
  function parse(v) { var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(v || ''), d = m && new Date(v + 'T00:00:00Z'); return d && d.getUTCDate() === +m[3] ? d : null; }
  function iso(d) { return d.toISOString().slice(0, 10); }
  function plus(d, n) { return new Date(+d + n * DAY); }
  function g2h(dt) { var p = {}; HF.formatToParts(dt).forEach(function (x) { p[x.type] = x.value; }); return { y: parseInt(p.year, 10), m: +p.month, d: +p.day }; }
  function h2g(y, m, d) {
    if (!HF || !(y > 1300 && y < 1600 && m >= 1 && m <= 12 && d >= 1 && d <= 30)) return null;
    var t = Math.round(d + Math.ceil(29.5 * (m - 1)) + (y - 1) * 354 + Math.floor((3 + 11 * y) / 30) + 1948439.5 - 1 - 2440587.5) * DAY;
    for (var k = 0; k <= 4; k++) for (var s = -1; s <= 1; s += 2) { var q = new Date(t + s * k * DAY), h = g2h(q); if (h.y === y && h.m === m && h.d === d) return q; }
    return null;
  }
  function fmt(d) {
    var o = { year: 'numeric', month: 'long', day: 'numeric', timeZone: 'UTC' };
    var g = new Intl.DateTimeFormat('ar-SA-u-ca-gregory-nu-latn', Object.assign({ weekday: 'long' }, o)).format(d), h = new Intl.DateTimeFormat('ar-SA-u-ca-islamic-umalqura-nu-latn', o).format(d);
    return g + 'م (الموافق ' + h + ')';
  }
  // H: العطل التي أدخلها المستخدم [[من، إلى]]
  function off(d, H) { var w = d.getUTCDay(); return w === 5 || w === 6 || (H || []).some(function (h) { return d >= h[0] && d <= h[1]; }); }
  function hijri(d, m) {
    var h = g2h(d), t = h.y * 12 + (h.m - 1) + m, y = Math.floor(t / 12), mo = t % 12 + 1;
    return h2g(y, mo, h.d) || h2g(y, mo, 29); // إذا كان الشهر تسعة وعشرين يومًا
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
  // المواعيد التي تُحفظ: لا مدة انتظار، ولا موعد مبني على تاريخ مفترض
  function dates(out, r) { return out.filter(function (o) { return o.s.kind !== 'done' && !o.spec; }).map(function (o) { return { title: o.s.t + ' (' + r.t + ')', date: iso(o.end), basis: span(o.s) + ' من ' + fmt(o.from) + '، ' + o.s.a + '. موعد استرشادي، فتحقق منه.' }; }); }
  var X = { parse: parse, iso: iso, plus: plus, g2h: g2h, h2g: h2g, fmt: fmt, off: off, compute: compute, span: span, dates: dates };
  if (typeof module === 'object' && module.exports) module.exports = X; else root.ALDL = X;
})(typeof window === 'undefined' ? this : window);
