/* أدوات مشتركة للحاسبات: طباعة، تحميل PDF، مشاركة، نسخ الرابط — كبسولات قانونية */
(function () {
  'use strict';
  var V = (document.querySelector('script[src*="calc-tools.js"]') || {}).src || '';
  var VQ = (V.split('?')[1] || '');
  var CSS = '/static/report.css' + (VQ ? '?' + VQ : '');
  var today = function () { return new Date().toLocaleDateString('ar-SA-u-ca-gregory-nu-latn', { year: 'numeric', month: 'long', day: 'numeric' }) + ' (' + new Date().toLocaleDateString('ar-SA-u-ca-islamic-umalqura-nu-latn', { year: 'numeric', month: 'long', day: 'numeric' }) + ')'; };

  function toast(msg) {
    var t = document.createElement('div'); t.className = 'ct-toast'; t.textContent = msg; document.body.appendChild(t);
    setTimeout(function () { t.classList.add('on'); }, 10); setTimeout(function () { t.classList.remove('on'); setTimeout(function () { t.remove(); }, 300); }, 2400);
  }
  function loadScript(src) {
    return new Promise(function (ok, no) { var s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = no; document.head.appendChild(s); });
  }
  function loadCss() {
    if (document.getElementById('ct-rep-css')) return Promise.resolve();
    return new Promise(function (ok) { var l = document.createElement('link'); l.id = 'ct-rep-css'; l.rel = 'stylesheet'; l.href = CSS; l.onload = ok; l.onerror = ok; document.head.appendChild(l); });
  }
  // الوثيقة الكاملة للتقرير
  function doc(o) {
    var BR = document.documentElement.dataset.brand || 'الطلحي للمحاماة', BL = document.documentElement.dataset.logo || '/static/img/logo-104.png';
    return '<header class="rh"><a class="rb" href="https://arablawyers.xyz/"><img src="' + BL + '" alt="" width="52" height="52"><span><b>' + BR + '</b><span>arablawyers.xyz</span></span></a><div class="rt"><h1>' + o.title + '</h1><span>نتيجة تقديرية بتاريخ ' + today() + '</span></div><img class="rq" src="/static/img/site-qr.png" alt="arablawyers.xyz" width="58" height="58"></header>' +
      o.body + '<footer class="rf"><b>أُعدّت هذه النتيجة بحاسبات موقع ' + BR + ': https://arablawyers.xyz</b><br>' + (o.disclaimer || 'نتيجة تقديرية للتوعية العامة، ولا تغني عن الصك أو الحكم أو قرار الجهة المختصة.') + '<br>رابط المسألة: <span dir="ltr">' + (o.url || location.href).slice(0, 160) + (String(o.url || '').length > 160 ? '…' : '') + '</span></footer>';
  }
  function print(o) {
    var w = null;
    try { w = window.open('', '_blank'); } catch (e) { w = null; }
    if (!w) { window.print(); return; }
    w.document.open();
    w.document.write('<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + o.title + '</title><link rel="stylesheet" href="' + CSS + '"></head><body class="rep rep-page">' +
      '<div class="rep-bar"><button onclick="window.print()">طباعة</button><button onclick="window.close()">إغلاق</button></div>' + doc(o) + '</body></html>');
    w.document.close();
    var go = function () { try { (w.document.fonts ? w.document.fonts.ready : Promise.resolve()).then(function () { setTimeout(function () { w.focus(); w.print(); }, 250); }); } catch (e) { w.print(); } };
    if (w.document.readyState === 'complete') go(); else w.addEventListener('load', go);
  }
  function pdf(o, btn) {
    var old = btn ? btn.textContent : '';
    if (btn) { btn.disabled = true; btn.textContent = 'جارٍ تجهيز الملف…'; }
    var done = function () { if (btn) { btn.disabled = false; btn.textContent = old; } };
    var host;
    Promise.all([loadCss(), window.htmlToImage ? 0 : loadScript('/static/vendor/html-to-image.js'), window.jspdf ? 0 : loadScript('/static/vendor/jspdf.umd.min.js')])
      .then(function () {
        host = document.createElement('div'); host.className = 'rep rep-pdf'; host.innerHTML = doc(o);
        host.style.cssText = 'position:fixed;top:0;left:-20000px;width:720px;background:#fff';
        document.body.appendChild(host);
        return document.fonts ? document.fonts.ready : 0;
      })
      .then(function () {
        // نقاط القطع: حدود العناصر حتى لا ينقسم سطر أو صف بين صفحتين
        var W = 720, PH = Math.floor(W * 277 / 190), base = host.getBoundingClientRect().top, H = host.scrollHeight, cuts = [0];
        var tops = Array.prototype.map.call(host.querySelectorAll('tr,li,p,h1,h2,h3,h4,.blk,dt,blockquote,.q,footer,header,table,details>summary'), function (e) { return Math.round(e.getBoundingClientRect().top - base); })
          .filter(function (y) { return y > 0 && y < H; }).sort(function (a, b) { return a - b; });
        while (H - cuts[cuts.length - 1] > PH) {
          var start = cuts[cuts.length - 1], lim = start + PH, best = 0;
          tops.forEach(function (y) { if (y > start + 80 && y <= lim) best = y; });
          cuts.push(best || lim);
        }
        cuts.push(H);
        return window.htmlToImage.toCanvas(host, { pixelRatio: 2, backgroundColor: '#ffffff', width: W, height: H, style: { left: '0', position: 'static' } })
          .then(function (cv) { return { cv: cv, cuts: cuts, W: W }; });
      })
      .then(function (r) {
        var J = window.jspdf.jsPDF, d = new J({ unit: 'mm', format: 'a4', compress: true }), k = r.cv.width / r.W, n = r.cuts.length - 1;
        for (var i = 0; i < n; i++) {
          var y0 = r.cuts[i], y1 = r.cuts[i + 1], c = document.createElement('canvas');
          c.width = r.cv.width; c.height = Math.ceil((y1 - y0) * k);
          var x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height);
          x.drawImage(r.cv, 0, Math.floor(y0 * k), c.width, c.height, 0, 0, c.width, c.height);
          if (i) d.addPage();
          d.addImage(c.toDataURL('image/jpeg', 0.92), 'JPEG', 10, 10, 190, (y1 - y0) * 190 / r.W);
          d.setFontSize(8); d.setTextColor(120); d.text((i + 1) + ' / ' + n, 105, 291, { align: 'center' }); d.text('arablawyers.xyz', 10, 291);
        }
        d.save(o.file || 'nateeja.pdf');
        toast('حُفظ ملف PDF');
      })
      .catch(function () { toast('تعذر إنشاء الملف، فاستعمل زر الطباعة واختر «حفظ بتنسيق PDF»'); })
      .then(function () { if (host) host.remove(); done(); });
  }
  function copy(url) {
    var ok = function () { toast('نُسخ رابط المسألة'); };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(url).then(ok, function () { fallback(); });
    else fallback();
    function fallback() { var t = document.createElement('textarea'); t.value = url; t.style.position = 'fixed'; t.style.opacity = '0'; document.body.appendChild(t); t.select(); try { document.execCommand('copy'); ok(); } catch (e) { prompt('انسخ الرابط:', url); } t.remove(); }
  }
  function share(o) {
    if (navigator.share) navigator.share({ title: o.title, text: o.title, url: o.url }).catch(function () {});
    else copy(o.url);
  }
  var BAR = '<div class="ct-bar" role="group" aria-label="حفظ النتيجة ومشاركتها">' +
    '<button type="button" data-ct="print">🖨 طباعة</button><button type="button" data-ct="pdf">⬇ تحميل PDF</button>' +
    '<button type="button" data-ct="share">↗ مشاركة المسألة</button><button type="button" data-ct="copy">🔗 نسخ الرابط</button><button type="button" data-ct="case">📁 حفظ في ملف قضية</button></div>';
  // حفظ المسألة في حساب المشترك (static/desk.js): المدخلات في الرابط نفسه، فتُفتح كما هي
  function toCase(o) {
    if (!window.ALCTX) return toast('الحفظ غير متاح الآن.');
    var h = (/#s=.+$/.exec(o.url || '') || [''])[0]; if (h.length > 20000) return toast('المسألة أكبر من الحد المسموح للحفظ. نزّلها ملف PDF.');
    window.ALCTX.need('سجّل دخولك لحفظ المسألة', function () { window.ALDESK.saveDraft({ kind: 'calc', key: location.pathname, title: o.title, data: h, url: location.pathname }); });
  }
  // get: دالة تعيد {title, body, url, file, disclaimer}
  function bind(box, get) {
    box.addEventListener('click', function (e) {
      var b = e.target.closest('[data-ct]'); if (!b) return;
      var o = get(), a = b.getAttribute('data-ct');
      if (a === 'case') toCase(o); else if (a === 'print') print(o); else if (a === 'pdf') pdf(o, b); else if (a === 'share') share(o); else copy(o.url);
    });
  }
  // حفظ حالة المدخلات في الرابط واسترجاعها
  function enc(state) { try { return location.origin + location.pathname + '#s=' + encodeURIComponent(btoa(unescape(encodeURIComponent(JSON.stringify(state))))); } catch (e) { return location.href; } }
  function dec() { var m = location.hash.match(/#s=(.+)$/); if (!m) return null; try { return JSON.parse(decodeURIComponent(escape(atob(decodeURIComponent(m[1]))))); } catch (e) { return null; } }

  /* ===== حقل التاريخ الموحد: ميلادي وهجري (أم القرى) بدل منتقي المتصفح ===== */
  var GM = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];
  var HM = ['محرم', 'صفر', 'ربيع الأول', 'ربيع الآخر', 'جمادى الأولى', 'جمادى الآخرة', 'رجب', 'شعبان', 'رمضان', 'شوال', 'ذو القعدة', 'ذو الحجة'];
  var HF = null; try { HF = new Intl.DateTimeFormat('en-u-ca-islamic-umalqura-nu-latn', { year: 'numeric', month: 'numeric', day: 'numeric', timeZone: 'UTC' }); } catch (e) {}
  function g2h(dt) { var p = {}; HF.formatToParts(dt).forEach(function (x) { p[x.type] = x.value; }); return { y: parseInt(p.year, 10), m: +p.month, d: +p.day }; }
  function h2g(y, m, d) {
    if (!HF || !(y > 1300 && y < 1600 && m >= 1 && m <= 12 && d >= 1 && d <= 30)) return null;
    var t = Math.round((d + Math.ceil(29.5 * (m - 1)) + (y - 1) * 354 + Math.floor((3 + 11 * y) / 30) + 1948439.5 - 1 - 2440587.5)) * 864e5;
    for (var i = 0; i < 6; i++) { var h = g2h(new Date(t)), df = (y - h.y) * 354 + (m - h.m) * 29.5 + (d - h.d); if (!df) return new Date(t); t += Math.round(df) * 864e5; }
    for (var k = -3; k <= 3; k++) { var q = g2h(new Date(t + k * 864e5)); if (q.y === y && q.m === m && q.d === d) return new Date(t + k * 864e5); }
    return null;
  }
  var pad = function (n) { return (n < 10 ? '0' : '') + n; };
  var isoOf = function (dt) { return dt.getUTCFullYear() + '-' + pad(dt.getUTCMonth() + 1) + '-' + pad(dt.getUTCDate()); };
  var parseIso = function (v) { var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(v || ''); if (!m) return null; var d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])); return d.getUTCDate() === +m[3] ? d : null; };
  var desc = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value');
  function opts(n, names) { var h = '<option value="">' + (names ? 'الشهر' : 'يوم') + '</option>'; for (var i = 1; i <= n; i++) h += '<option value="' + i + '">' + (names ? i + ' - ' + names[i - 1] : i) + '</option>'; return h; }
  function dateField(inp) {
    if (inp._dt) return; inp._dt = true;
    var box = document.createElement('span'); box.className = 'dt';
    box.innerHTML = '<span class="dt-r"><b>ميلادي</b><select class="gd" aria-label="اليوم الميلادي">' + opts(31) + '</select><select class="gm" aria-label="الشهر الميلادي">' + opts(12, GM) + '</select><input class="gy" type="number" inputmode="numeric" min="1900" max="2200" placeholder="سنة" aria-label="السنة الميلادية"></span>' +
      (HF ? '<span class="dt-r"><b>هجري</b><select class="hd" aria-label="اليوم الهجري">' + opts(30) + '</select><select class="hm" aria-label="الشهر الهجري">' + opts(12, HM) + '</select><input class="hy" type="number" inputmode="numeric" min="1300" max="1600" placeholder="سنة" aria-label="السنة الهجرية"></span>' : '') +
      '<span class="dt-f"><small class="dt-c"></small><button type="button" class="dt-t">اليوم</button></span>';
    inp.type = 'text'; inp.hidden = true; inp.setAttribute('aria-hidden', 'true'); inp.tabIndex = -1;
    inp.after(box);
    var q = function (c) { return box.querySelector('.' + c); }, note = q('dt-c');
    function show(d, skip) {
      if (skip !== 'g') { q('gd').value = d ? d.getUTCDate() : ''; q('gm').value = d ? d.getUTCMonth() + 1 : ''; q('gy').value = d ? d.getUTCFullYear() : ''; }
      if (HF && skip !== 'h') { var h = d ? g2h(d) : null; q('hd').value = h ? h.d : ''; q('hm').value = h ? h.m : ''; q('hy').value = h ? h.y : ''; }
      note.textContent = d ? 'التاريخ: ' + d.getUTCDate() + ' ' + GM[d.getUTCMonth()] + ' ' + d.getUTCFullYear() + 'م' + (HF ? ' الموافق ' + (function (h) { return h.d + ' ' + HM[h.m - 1] + ' ' + h.y + 'هـ'; })(g2h(d)) : '') : '';
      note.classList.remove('err');
    }
    function commit(d) { desc.set.call(inp, d ? isoOf(d) : ''); inp.dispatchEvent(new Event('input', { bubbles: true })); inp.dispatchEvent(new Event('change', { bubbles: true })); }
    function bad(t, keep) {
      ['gd', 'gm', 'gy', 'hd', 'hm', 'hy'].forEach(function (c) { if (q(c) && c.charAt(0) !== keep) q(c).value = ''; });
      note.textContent = t; note.classList.add('err');
    }
    function fromG() {
      var d = +q('gd').value, m = +q('gm').value, y = +q('gy').value;
      if (!d || !m || !(y >= 1900 && y <= 2200)) { if (!d && !m && !q('gy').value) { show(null); commit(null); } return; }
      var dt = parseIso(y + '-' + pad(m) + '-' + pad(d));
      if (!dt) { bad('تاريخ ميلادي غير صحيح: ' + GM[m - 1] + ' ' + y + ' لا يبلغ ' + d + ' يومًا', 'g'); commit(null); return; }
      show(dt, 'g'); commit(dt);
    }
    function fromH() {
      var d = +q('hd').value, m = +q('hm').value, y = +q('hy').value;
      if (!d || !m || !(y > 1300 && y < 1600)) return;
      var dt = h2g(y, m, d);
      if (!dt) { bad('تاريخ هجري غير صحيح: قد لا يكون شهر ' + HM[m - 1] + ' ' + y + 'هـ ثلاثين يومًا في تقويم أم القرى', 'h'); commit(null); return; }
      show(dt, 'h'); commit(dt);
    }
    ['gd', 'gm'].forEach(function (c) { q(c).addEventListener('change', fromG); }); q('gy').addEventListener('input', fromG);
    if (HF) { ['hd', 'hm'].forEach(function (c) { q(c).addEventListener('change', fromH); }); q('hy').addEventListener('input', fromH); }
    q('dt-t').addEventListener('click', function () { var n = new Date(); var d = new Date(Date.UTC(n.getFullYear(), n.getMonth(), n.getDate())); show(d); commit(d); });
    // أي تعيين برمجي للقيمة (استرجاع المسألة من الرابط) يحدّث الحقلين
    Object.defineProperty(inp, 'value', { configurable: true, get: function () { return desc.get.call(inp); }, set: function (v) { desc.set.call(inp, v); show(parseIso(v)); } });
    show(parseIso(desc.get.call(inp)));
  }
  function initDates() { Array.prototype.forEach.call(document.querySelectorAll('input[type="date"]'), dateField); }
  initDates();
  window.CalcTools = { BAR: BAR, bind: bind, print: print, pdf: pdf, share: share, copy: copy, enc: enc, dec: dec, toast: toast, g2h: g2h, h2g: h2g, initDates: initDates };
})();
