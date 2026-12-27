/* دوال برنامج المكتب الخالصة: قراءة التواريخ الهجرية والميلادية، وقراءة ملفات Excel وCSV، ومطابقة الأعمدة، وتعبئة النماذج، وأعمار المستحقات.
   لا تلمس الشاشة ولا الشبكة، وتُختبر وحدها في tools/tests/office.lib.test.js. تعتمد على static/deadline-core.js في التقويم. */
(function (root) {
  'use strict';
  var DL = typeof module === 'object' && module.exports ? require('./deadline-core.js') : root.ALDL;
  function pad(n) { return ('0' + n).slice(-2); }
  function lat(s) { return String(s == null ? '' : s).replace(/[٠-٩]/g, function (c) { return '٠١٢٣٤٥٦٧٨٩'.indexOf(c); }); }
  function nz(s) { return lat(s).toLowerCase().replace(/[\u064b-\u0652\u0640]/g, '').replace(/[أإآ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي').replace(/[\u200e\u200f]/g, '').replace(/\s+/g, ' ').trim(); }

  // ---- التواريخ ----
  var HM = ['محرم', 'صفر', 'ربيع الاول', 'ربيع الاخر', 'جمادي الاولي', 'جمادي الاخره', 'رجب', 'شعبان', 'رمضان', 'شوال', 'ذو القعده', 'ذو الحجه'];
  var GM = ['يناير', 'فبراير', 'مارس', 'ابريل', 'مايو', 'يونيو', 'يوليو', 'اغسطس', 'سبتمبر', 'اكتوبر', 'نوفمبر', 'ديسمبر'];
  var ALT = { 'ربيع الثاني': 4, 'جمادي الثانيه': 6, 'ذي القعده': 11, 'ذي الحجه': 12 };
  function ymd(y, m, d) {
    if (!(m >= 1 && m <= 12 && d >= 1 && d <= 31)) return '';
    if (y >= 1300 && y < 1500) { var g = DL.h2g(y, m, d); return g ? DL.iso(g) : ''; }
    if (y < 1900 || y > 2200) return '';
    var s = y + '-' + pad(m) + '-' + pad(d); return DL.parse(s) ? s : '';
  }
  // يقبل 2026-12-26 و26/12/2026 و1448/7/17 و17/7/1448هـ و«17 رجب 1448» ورقم Excel التسلسلي، ويعيد YYYY-MM-DD أو ''
  function anyDate(v, serial, d1904) {
    var s = nz(v).replace(/(ه|هـ|م)$/, '').trim(), m;
    if (serial && /^\d{4,5}(\.\d+)?$/.test(s) && +s > 3000) return new Date(Math.round((Math.floor(+s) + (d1904 ? 1462 : 0) - 25569) * 864e5)).toISOString().slice(0, 10);
    if ((m = /^(\d{4})\s*[-\/.]\s*(\d{1,2})\s*[-\/.]\s*(\d{1,2})(?:[t ].*)?$/.exec(s))) return ymd(+m[1], +m[2], +m[3]);
    if ((m = /^(\d{1,2})\s*[-\/.]\s*(\d{1,2})\s*[-\/.]\s*(\d{4})(?: .*)?$/.exec(s))) return ymd(+m[3], +m[2], +m[1]);
    if ((m = /^(\d{1,2}) (\D+?),? (\d{4})$/.exec(s))) { var n = m[2].trim(), y = +m[3], i = y < 1500 ? HM.indexOf(n) + 1 || ALT[n] || 0 : GM.indexOf(n) + 1; return i ? ymd(y, i, +m[1]) : ''; }
    return '';
  }
  function anyTime(v) {
    var s = nz(v), m;
    if (/^0?\.\d+$/.test(s) || s === '0') { var t = Math.round(+s * 1440); return pad(Math.floor(t / 60) % 24) + ':' + pad(t % 60); }
    if ((m = /^(\d{1,2}):(\d{2})(?::\d{2})?\s*(ص|م|am|pm|صباحا|مساء)?$/.exec(s))) { var h = +m[1]; if (/^(م|pm|مساء)$/.test(m[3] || '') && h < 12) h += 12; if (/^(ص|am|صباحا)$/.test(m[3] || '') && h === 12) h = 0; return h < 24 && +m[2] < 60 ? pad(h) + ':' + m[2] : ''; }
    return '';
  }

  // ---- الجداول ----
  function parseCsv(s) {
    s = s.replace(/^\ufeff/, ''); var h = s.split('\n')[0], sep = [',', ';', '\t'].sort(function (a, b) { return h.split(b).length - h.split(a).length; })[0], R = [], r = [], c = '', q = false;
    for (var i = 0; i < s.length; i++) {
      var x = s[i];
      if (q) { if (x !== '"') c += x; else if (s[i + 1] === '"') { c += '"'; i++; } else q = false; }
      else if (x === '"' && !c) q = true; else if (x === sep) { r.push(c); c = ''; } else if (x === '\n') { r.push(c.replace(/\r$/, '')); R.push(r); r = []; c = ''; } else c += x;
    }
    if (c || r.length) { r.push(c.replace(/\r$/, '')); R.push(r); } return R.filter(function (r) { return r.some(function (x) { return x.trim(); }); });
  }
  async function inflate(u) { return new Uint8Array(await new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer()); }
  async function unzip(buf, want) {
    var v = new DataView(buf), u = new Uint8Array(buf), e = buf.byteLength - 22, o = {}, td = new TextDecoder(), total = 0;
    while (e >= 0 && v.getUint32(e, true) !== 0x06054b50) e--; if (e < 0) throw new Error('zip');
    for (var i = 0, n = v.getUint16(e + 10, true), p = v.getUint32(e + 16, true); i < n; i++) {
      var me = v.getUint16(p + 10, true), cs = v.getUint32(p + 20, true), us = v.getUint32(p + 24, true), nl = v.getUint16(p + 28, true), xl = v.getUint16(p + 30, true), cl = v.getUint16(p + 32, true), at = v.getUint32(p + 42, true), name = td.decode(u.subarray(p + 46, p + 46 + nl));
      if (want(name)) { total += us; if (total > 8e7) throw new Error('big'); var st = at + 30 + v.getUint16(at + 26, true) + v.getUint16(at + 28, true), raw = u.subarray(st, st + cs); o[name] = td.decode(me ? await inflate(raw) : raw); }
      p += 46 + nl + xl + cl;
    }
    return o;
  }
  // أول ورقة ظاهرة في ملف xlsx: صفوف من النصوص. الخلية الرقمية تُعاد كما هي، ويُحوَّل رقم التاريخ عند مطابقة العمود
  async function readXlsx(buf) {
    var z = await unzip(buf, function (n) { return /^xl\/(workbook\.xml|_rels\/workbook\.xml\.rels|sharedStrings\.xml|worksheets\/[^\/]+\.xml)$/.test(n); });
    function xml(s) { return new DOMParser().parseFromString(s, 'application/xml'); }
    function tags(n, t) { return Array.prototype.slice.call(n.getElementsByTagNameNS('*', t)); }
    var wb = xml(z['xl/workbook.xml']), rel = {}, sh = tags(wb, 'sheet').filter(function (s) { return !/hidden/i.test(s.getAttribute('state') || ''); })[0], pr = tags(wb, 'workbookPr')[0];
    tags(xml(z['xl/_rels/workbook.xml.rels']), 'Relationship').forEach(function (r) { rel[r.getAttribute('Id')] = r.getAttribute('Target'); });
    var id = sh.getAttribute('r:id') || sh.getAttributeNS('http://schemas.openxmlformats.org/officeDocument/2006/relationships', 'id'), path = String(rel[id] || '').replace(/^\//, ''); if (path.indexOf('xl/') !== 0) path = 'xl/' + path;
    var ss = z['xl/sharedStrings.xml'] ? tags(xml(z['xl/sharedStrings.xml']), 'si').map(function (s) { return tags(s, 't').filter(function (t) { return t.parentNode.localName !== 'rPh'; }).map(function (t) { return t.textContent; }).join(''); }) : [], R = [];
    tags(xml(z[path]), 'row').forEach(function (r) {
      var a = [], k = 0; tags(r, 'c').forEach(function (c) {
        var ref = (c.getAttribute('r') || '').replace(/\d/g, ''), i = ref ? ref.split('').reduce(function (n, x) { return n * 26 + x.charCodeAt(0) - 64; }, 0) - 1 : k, t = c.getAttribute('t'), w = tags(c, 'v')[0], x = w ? w.textContent : '';
        while (a.length < i) a.push(''); a[i] = t === 's' ? ss[+x] || '' : t === 'inlineStr' ? tags(c, 't').map(function (y) { return y.textContent; }).join('') : t === 'b' ? (x === '1' ? 'نعم' : 'لا') : t === 'e' ? '' : x; k = i + 1;
      }); if (a.some(function (x) { return String(x).trim(); })) R.push(a.map(String));
    });
    return { rows: R, d1904: !!pr && /^(1|true)$/.test(pr.getAttribute('date1904') || '') };
  }
  // مرادفات شائعة لعناوين الأعمدة في سجلات المكاتب، فوق عنوان الخانة نفسه
  var SYN = {
    client: { name: ['اسم العميل', 'العميل', 'الموكل', 'اسم الموكل', 'client', 'client name', 'name'], phone: ['رقم الجوال', 'الهاتف', 'رقم الهاتف', 'جوال', 'phone', 'mobile'], email: ['البريد الالكتروني', 'الايميل', 'ايميل', 'email', 'e-mail'], nid: ['رقم الهويه', 'الهويه', 'السجل التجاري', 'رقم السجل', 'رقم السجل التجاري', 'id'], kind: ['نوع العميل', 'النوع'], rep: ['ممثل العميل', 'جهه الاتصال', 'المفوض'], poa: ['الوكاله'], poaExp: ['تاريخ انتهاء الوكاله', 'نهايه الوكاله'], addr: ['العنوان الوطني', 'address'], notes: ['ملاحظه', 'notes'] },
    'case': { title: ['القضيه', 'موضوع القضيه', 'موضوع الدعوي', 'الموضوع', 'اسم القضيه', 'case', 'title'], client: ['اسم العميل', 'الموكل', 'اسم الموكل', 'client'], no: ['رقم الدعوي', 'رقم القضيه في ناجز', 'case number', 'case no'], ref: ['رقم الملف', 'الرقم الداخلي', 'file no'], court: ['المحكمه', 'الجهه', 'court'], circ: ['رقم الدائره', 'circuit'], opp: ['الخصم', 'اسم الخصم', 'opponent'], oppLaw: ['محامي الخصم'], side: ['الصفه', 'صفه الموكل'], type: ['نوع الدعوي', 'التصنيف'], stage: ['المرحله الحاليه', 'درجه التقاضي'], status: ['حاله القضيه', 'status'], lead: ['المحامي', 'المسؤول', 'lawyer'], filed: ['تاريخ الدعوي', 'تاريخ التسجيل'], value: ['المبلغ', 'مبلغ المطالبه', 'قيمه الدعوي'], judg: ['الحكم', 'منطوق الحكم'], facts: ['الوقائع', 'ملخص', 'ملاحظات'] },
    event: { title: ['الموضوع', 'الجلسه', 'العنوان'], 'case': ['رقم القضيه', 'رقم الدعوي', 'case number', 'اسم القضيه'], date: ['تاريخ الجلسه', 'موعد الجلسه', 'date'], time: ['الساعه', 'وقت الجلسه', 'time'], place: ['المكان', 'رابط الجلسه', 'القاعه'], kind: ['نوع الموعد'], who: ['المحامي'], res: ['ما تم', 'نتيجه الجلسه', 'القرار'] }
  };
  function guess(t, F, head) {
    var used = {}, S = SYN[t] || {}, out = head.map(function () { return ''; });
    function pass(test) { head.forEach(function (h, i) { if (out[i]) return; var n = nz(h).replace(/[:*]/g, '').trim(); if (!n) return; F.some(function (f) { if (used[f.k] || !test(n, f)) return false; used[f.k] = 1; out[i] = f.k; return true; }); }); }
    pass(function (n, f) { return nz(f.l) === n; }); pass(function (n, f) { return (S[f.k] || []).indexOf(n) > -1; }); return out;
  }

  // ---- تعبئة النماذج (صيغة content/templates نفسها، انظر tools/templates.py) نصًّا عاديًا ----
  var ORD = ['الأول', 'الثاني', 'الثالث', 'الرابع', 'الخامس', 'السادس', 'السابع', 'الثامن', 'التاسع', 'العاشر', 'الحادي عشر', 'الثاني عشر', 'الثالث عشر', 'الرابع عشر', 'الخامس عشر', 'السادس عشر', 'السابع عشر', 'الثامن عشر', 'التاسع عشر', 'العشرون', 'الحادي والعشرون', 'الثاني والعشرون', 'الثالث والعشرون', 'الرابع والعشرون', 'الخامس والعشرون'];
  var BL = '..........';
  function dt(v) { var d = DL.parse(v); return d ? new Intl.DateTimeFormat('ar-SA-u-ca-gregory-nu-latn', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' }).format(d) + 'م (الموافق ' + new Intl.DateTimeFormat('ar-SA-u-ca-islamic-umalqura-nu-latn', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' }).format(d) + ')' : ''; }
  function fill(d, v) {
    var F = {}, out = [], n = 0, li = 0; d.f.forEach(function (f) { F[f[0]] = f; });
    function val(id) { var x = v[id], k = (F[id] || [])[2]; if (k === 'money') { var a = parseFloat(lat(x).replace(/[,،٬\s]/g, '')); return a > 0 ? a.toLocaleString('en-US', { maximumFractionDigits: 2 }) + ' ريال' : ''; } return k === 'date' ? dt(x) : k === 'check' ? (x ? 'نعم' : '') : String(x == null ? '' : x).trim(); }
    function inl(s) { return s.replace(/\{(\w+)(?:\|([^{}]*))?\}/g, function (_, id, o) { var x = val(id); return o === undefined ? x || BL : x ? o.split('$').join(x) : ''; }).replace(/\*\*(.+?)\*\*/g, '$1'); }
    function lines(id) { var a = String(v[id] || '').split(/\n+/).map(function (x) { return x.trim(); }).filter(Boolean); return a.length ? a : [BL]; }
    if (d.head) out.push([v.city, dt(v.date)].filter(Boolean).join('، '));
    d.b.forEach(function (ln) {
      var m, ok = true; while ((m = /^([?!])(\w+)(?:=([^ ]+))? /.exec(ln))) { ok = ok && (m[3] ? v[m[2]] === m[3].replace(/_/g, ' ') : !!val(m[2]) === (m[1] === '?')); ln = ln.slice(m[0].length); } if (!ok) return;
      if (/^\+ /.test(ln)) return void out.push(++li + '. ' + inl(ln.slice(2))); li = 0;
      if (/^\* \w+$/.test(ln)) lines(ln.slice(2)).forEach(function (x, i) { out.push((i + 1) + '. ' + x); });
      else if (/^> \w+$/.test(ln)) lines(ln.slice(2)).forEach(function (x) { out.push(x); });
      else if (/^@/.test(ln)) { var k = ln.slice(1), p = d.p[k]; out.push(p[0] + ' (' + p[1] + '): ' + (val(k) || BL) + '، رقم الهوية أو السجل التجاري: ' + BL + (val(k + '_ad') ? '، وعنوانه: ' + val(k + '_ad') : '') + (val(k + '_rep') ? '، ويمثله: ' + val(k + '_rep') : '') + '.'); }
      else if (/^## /.test(ln)) out.push('البند ' + ORD[n++] + ': ' + inl(ln.slice(3))); else { var t = inl(ln.replace(/^# /, '')); if (t.trim()) out.push(t); }
    });
    if (d.head && d.end !== '') out.push(d.end || 'وتقبلوا وافر التحية والتقدير.');
    (d.s || []).forEach(function (s) { out.push(s[0] + ': ' + ((s[1] && val(s[1])) || BL) + '\nالتوقيع: ' + BL); });
    return out.filter(Boolean).join('\n');
  }
  // قوالب المكتب الخاصة: {العميل} و{رقم القضية}… والمتغير الذي لا قيمة له يبقى فراغًا منقوطًا
  function merge(text, v) { return String(text || '').replace(/\{([^{}\n]{2,30})\}/g, function (m, k) { k = k.trim(); return Object.prototype.hasOwnProperty.call(v, k) ? v[k] || BL : m; }); }

  // ---- أعمار المستحقات: تُخصم المقبوضات من أقدم دفعة، وما بقي بلا جدول لا يُعد متأخرًا ----
  // ما حلّ موعده من اتفاق الأتعاب وما حُصّل منه. والاتفاق بلا دفعات لا يُعد متأخرًا (كما في ages)، فيُحسب منه ما قُبض وحده
  function dues(sched, paid, today) {
    var a = (sched || []).filter(function (s) { return s.d; }), p = paid || 0, due = a.length ? a.reduce(function (n, s) { return n + (s.d <= today ? +s.a || 0 : 0); }, 0) : p;
    return { due: Math.round(due * 100) / 100, got: Math.round(Math.min(due, p) * 100) / 100 };
  }
  function ages(total, sched, paid, today) {
    var o = { cur: 0, a: 0, b: 0, c: 0, d: 0 }, left = paid, rest = total, T = +DL.parse(today);
    (sched || []).filter(function (s) { return s.a > 0; }).slice().sort(function (x, y) { return String(x.d || '9').localeCompare(String(y.d || '9')); }).forEach(function (s) {
      var u = Math.min(left, s.a), r = Math.round((s.a - u) * 100) / 100, n = s.d ? Math.round((T - DL.parse(s.d)) / 864e5) : 0; left -= u; rest -= s.a;
      o[n <= 0 ? 'cur' : n <= 30 ? 'a' : n <= 60 ? 'b' : n <= 90 ? 'c' : 'd'] += r;
    });
    o.cur += Math.max(0, rest - left); Object.keys(o).forEach(function (k) { o[k] = Math.round(o[k] * 100) / 100; }); return o;
  }
  // الموعد التالي للمهمة المتكررة، وآخر الشهر يبقى آخر الشهر
  function nextRep(d, rep) { var x = DL.parse(d); if (!x) return ''; if (rep === 'w') return DL.iso(DL.plus(x, 7)); var day = x.getUTCDate(), y = x.getUTCFullYear(), m = x.getUTCMonth() + (rep === 'q' ? 3 : 1); return DL.iso(new Date(Date.UTC(y, m, Math.min(day, new Date(Date.UTC(y, m + 1, 0)).getUTCDate())))); }

  var X = { nz: nz, anyDate: anyDate, anyTime: anyTime, parseCsv: parseCsv, readXlsx: readXlsx, guess: guess, fill: fill, merge: merge, ages: ages, dues: dues, nextRep: nextRep, dt: dt };
  if (typeof module === 'object' && module.exports) module.exports = X; else root.OFL = X;
})(typeof window === 'undefined' ? this : window);
