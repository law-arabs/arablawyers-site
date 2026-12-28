/* أدوات مشتركة بين برنامج المكتب (office.js) وصفحة العميل (client.js): التهريب والتواريخ والأرقام وعرض ملخص القضية للعميل */
(function () {
  'use strict';
  var EN = '٠١٢٣٤٥٦٧٨٩';
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function pad(n) { return ('0' + n).slice(-2); }
  function iso(d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function today() { return iso(new Date()); }
  function addD(s, n) { var d = new Date(s + 'T12:00'); d.setDate(d.getDate() + n); return iso(d); }
  function days(s) { return Math.round((new Date(s + 'T12:00') - new Date(today() + 'T12:00')) / 864e5); }
  var LONG = { day: 'numeric', month: 'long', year: 'numeric' };
  function loc(s, cal, o) { try { return s ? new Date(s + 'T12:00').toLocaleDateString('ar-SA-u-ca-' + cal + '-nu-latn', o || LONG) : ''; } catch (e) { return s; } }
  function fmt(s, o) { return loc(s, 'gregory', o); }
  function hij(s, o) { return loc(s, 'islamic-umalqura', o); }
  function dual(s) { return s ? esc(fmt(s)) + ' <small>' + esc(hij(s)) + '</small>' : ''; }
  function when(n) { var a = Math.abs(n), d = a + (a < 11 ? ' أيام' : ' يومًا'); return n === 0 ? 'اليوم' : n === 1 ? 'غدًا' : n === 2 ? 'بعد يومين' : n > 0 ? 'بعد ' + d : n === -1 ? 'أمس' : n === -2 ? 'قبل يومين' : 'قبل ' + d; }
  function lat(s) { return String(s == null ? '' : s).replace(/[٠-٩]/g, function (c) { return EN.indexOf(c); }); }
  function num(v) { var n = parseFloat(lat(v).replace(/٫/g, '.').replace(/[,،٬\s]/g, '')); return isFinite(n) ? Math.round(n * 100) / 100 : 0; }
  function mon(n) { n = Math.round((n || 0) * 100) / 100; return n.toLocaleString('en-US', { minimumFractionDigits: n % 1 ? 2 : 0, maximumFractionDigits: 2 }) + ' ريال'; }
  function nz(s) { return lat(s).toLowerCase().replace(/[\u064b-\u0652\u0640]/g, '').replace(/[أإآ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي').replace(/\s+/g, ' ').trim(); }
  function url(u) { return /^(https:\/\/|\/(?![\/\\]))/.test(u || '') ? u : ''; }
  function ms(t) { return t && t.toMillis ? t.toMillis() : +new Date(t || 0); }
  function tag(t, c) { return '<span class="tg ' + (c || '') + '">' + esc(t) + '</span>'; }
  function UL(a, f) { return a.length ? '<ul class="ls">' + a.map(f).join('') + '</ul>' : '<p class="em">ما فيه شي هنا.</p>'; }
  function toast(t) { var e = document.querySelector('.ts'); if (e) e.remove(); e = document.createElement('div'); e.className = 'ts'; e.setAttribute('role', 'status'); e.textContent = t; (document.querySelector('dialog[open]') || document.body).appendChild(e); setTimeout(function () { e.remove(); }, 3500); }
  // تقويم .ics: a = [{id, n العنوان, d التاريخ, h الوقت, p المكان}]
  function ics(a) {
    function z(s) { return String(s || '').replace(/[\\;,]/g, '\\$&').replace(/\r?\n/g, '\\n'); }
    var out = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//office//ar', 'CALSCALE:GREGORIAN'], now = new Date().toISOString().replace(/[-:]|\.\d+/g, '');
    a.forEach(function (e) {
      var d = e.d.replace(/-/g, '');
      out.push('BEGIN:VEVENT', 'UID:' + e.id + '@office', 'DTSTAMP:' + now);
      // المملكة على +03:00 طوال السنة، فيُكتب الوقت بالتوقيت العالمي
      if (e.h) out.push('DTSTART:' + new Date(e.d + 'T' + e.h + ':00+03:00').toISOString().replace(/[-:]|\.\d+/g, ''), 'DURATION:PT1H'); else out.push('DTSTART;VALUE=DATE:' + d);
      out.push('SUMMARY:' + z(e.n), 'LOCATION:' + z(e.p), 'BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:' + z(e.n), 'TRIGGER:-P1D', 'END:VALARM', 'END:VEVENT');
    });
    return out.concat('END:VCALENDAR').join('\r\n');
  }
  function download(name, text, type) { var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type: type || 'application/json' })); a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 30000); }
  // ملخص القضية كما يراه العميل، وهو نفسه ما يعاينه المحامي قبل النشر
  function clientHtml(j) {
    return '<section class="c"><h2>' + esc(j.title) + '</h2><p>' + esc([j.no && 'رقم القضية ' + j.no, j.court, j.stage].filter(Boolean).join(' · ')) + '</p>' +
      (j.msgs.length ? '<h3>رسائل المكتب</h3>' + UL(j.msgs, function (m) { return '<li><span style="white-space:pre-wrap">' + esc(m.t) + '</span><small>' + esc(fmt(m.d)) + '</small></li>'; }) : '') +
      ((j.need || []).length ? '<h3>المطلوب منك</h3>' + UL(j.need, function (n) { return '<li>' + esc(n) + '</li>'; }) : '') +
      ((j.files || []).length ? '<h3>مستندات من المكتب</h3><div class="fcs">' + j.files.map(function (f, i) { return '<button type="button" class="fc" data-jf="' + i + '"><span>' + esc(f.t) + '</span><small>' + esc(window.DF.size(f.s)) + '</small></button>'; }).join('') + '</div>' : '') +
      '<h3>المواعيد</h3>' + UL(j.events, function (e) {
        return '<li><b>' + esc(e.t + (e.n ? ': ' + e.n : '')) + '</b><span class="m">' + (e.x || days(e.d) < 0 ? tag('انتهى', 'x') : tag(when(days(e.d)))) + '</span><small>' + esc(fmt(e.d) + ' الموافق ' + hij(e.d) + (e.h ? '، الساعة ' + e.h : '')) +
          (e.p ? ' · ' + (url(e.p) ? '<a href="' + esc(e.p) + '" target="_blank" rel="noopener noreferrer">رابط الحضور</a>' : esc(e.p)) : '') + '</small>' + (e.s ? '<small style="color:inherit">' + esc(e.s) + '</small>' : '') + '</li>';
      }) + '</section>';
  }
  window.DU = { esc: esc, pad: pad, iso: iso, today: today, addD: addD, days: days, fmt: fmt, hij: hij, dual: dual, when: when, lat: lat, num: num, mon: mon, nz: nz, url: url, ms: ms, tag: tag, UL: UL, toast: toast, ics: ics, download: download, clientHtml: clientHtml };
})();
