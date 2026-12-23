/* تصدير Word وPDF من المتصفح: ملف docx حقيقي من اليمين إلى اليسار بحواشٍ سفلية للإحالات، ونسخة طباعة من المحتوى نفسه.
   المحتوى كتل: {k:'title|h1|h2|p|q|li|small|left', r:[{t, b, i, hl:'y|g|b|p', fn:'نص الحاشية', a:'رابط'}]}. لا يُرسل شيء إلى أي خادم. */
(function () {
  'use strict';
  var X = function (s) { return String(s == null ? '' : s).replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\uFFFE\uFFFF]/g, '').replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var HL = { y: 'FFF2A8', g: 'CDEFC4', b: 'CBE3FF', p: 'FFD3E2' };
  var W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"';
  var HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n';

  // ---- ZIP دون ضغط ----
  var T = null;
  function crc(b) {
    if (!T) { T = []; for (var n = 0; n < 256; n++) { var c = n; for (var k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; T[n] = c >>> 0; } }
    var r = 0xFFFFFFFF; for (var i = 0; i < b.length; i++) r = T[(r ^ b[i]) & 255] ^ (r >>> 8); return (r ^ 0xFFFFFFFF) >>> 0;
  }
  function zip(files) {
    var enc = new TextEncoder(), out = [], cd = [], off = 0, d = new Date();
    var tm = (d.getHours() << 11) | (d.getMinutes() << 5) | (d.getSeconds() >> 1), dt = ((d.getFullYear() - 1980) << 9) | ((d.getMonth() + 1) << 5) | d.getDate();
    function hd(sig, extra) { var v = new DataView(new ArrayBuffer(extra)); v.setUint32(0, sig, true); return v; }
    files.forEach(function (f) {
      var nm = enc.encode(f[0]), b = enc.encode(f[1]), c = crc(b);
      var h = hd(0x04034b50, 30); h.setUint16(4, 20, true); h.setUint16(6, 0x800, true); h.setUint16(10, tm, true); h.setUint16(12, dt, true); h.setUint32(14, c, true); h.setUint32(18, b.length, true); h.setUint32(22, b.length, true); h.setUint16(26, nm.length, true);
      var e = hd(0x02014b50, 46); e.setUint16(4, 20, true); e.setUint16(6, 20, true); e.setUint16(8, 0x800, true); e.setUint16(12, tm, true); e.setUint16(14, dt, true); e.setUint32(16, c, true); e.setUint32(20, b.length, true); e.setUint32(24, b.length, true); e.setUint16(28, nm.length, true); e.setUint32(42, off, true);
      out.push(h.buffer, nm, b); cd.push(e.buffer, nm); off += 30 + nm.length + b.length;
    });
    var size = cd.reduce(function (s, x) { return s + (x.byteLength); }, 0), z = hd(0x06054b50, 22);
    z.setUint16(8, files.length, true); z.setUint16(10, files.length, true); z.setUint32(12, size, true); z.setUint32(16, off, true);
    return new Blob(out.concat(cd, [z.buffer]), { type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' });
  }

  // ---- كتل المحتوى إلى WordprocessingML ----
  function build(blocks) {
    var notes = [], links = [];
    function text(s) { return X(s).split('\n').map(function (l) { return '<w:t xml:space="preserve">' + l + '</w:t>'; }).join('<w:br/>'); }
    function run(r) {
      // ترتيب عناصر rPr في المواصفة: b ثم i ثم color ثم shd ثم rtl
      var p = '<w:rPr>' + (r.b ? '<w:b/><w:bCs/>' : '') + (r.i ? '<w:i/><w:iCs/>' : '') + (r.a ? '<w:color w:val="1E4FA8"/>' : '') + (r.hl ? '<w:shd w:val="clear" w:color="auto" w:fill="' + (HL[r.hl] || HL.y) + '"/>' : '') + '<w:rtl/></w:rPr>';
      var x = '<w:r>' + p + text(r.t) + '</w:r>';
      if (r.a && /^https?:/.test(r.a)) { links.push(r.a); x = '<w:hyperlink r:id="lk' + links.length + '">' + x + '</w:hyperlink>'; }
      if (r.fn) { notes.push(r.fn); x += '<w:r><w:rPr><w:rStyle w:val="FootnoteReference"/><w:rtl/></w:rPr><w:footnoteReference w:id="' + (notes.length + 1) + '"/></w:r>'; }
      return x;
    }
    var ST = { title: 'Title', h1: 'Heading1', h2: 'Heading2', q: 'Quote', small: 'Small', li: 'Item', left: 'LeftLine' };
    var body = blocks.map(function (b) {
      if (b.k === 'break') return '<w:p><w:r><w:br w:type="page"/></w:r></w:p>';
      return '<w:p><w:pPr>' + (ST[b.k] ? '<w:pStyle w:val="' + ST[b.k] + '"/>' : '') + '<w:bidi/></w:pPr>' + (b.r || []).map(run).join('') + '</w:p>';
    }).join('');
    var F = '<w:rFonts w:ascii="Sakkal Majalla" w:hAnsi="Sakkal Majalla" w:eastAsia="Arial" w:cs="Sakkal Majalla"/>';
    function st(id, name, ppr, rpr, dflt) { return '<w:style w:type="paragraph"' + (dflt ? ' w:default="1"' : '') + ' w:styleId="' + id + '"><w:name w:val="' + name + '"/>' + (dflt ? '' : '<w:basedOn w:val="Normal"/>') + '<w:qFormat/><w:pPr>' + ppr + '</w:pPr><w:rPr>' + rpr + '</w:rPr></w:style>'; }
    function sz(n, extra) { return (extra || '') + '<w:sz w:val="' + n + '"/><w:szCs w:val="' + n + '"/>'; }
    var B = '<w:b/><w:bCs/>';
    var styles = HEAD + '<w:styles ' + W + '><w:docDefaults><w:rPrDefault><w:rPr>' + F + '<w:sz w:val="30"/><w:szCs w:val="30"/><w:lang w:val="ar-SA" w:bidi="ar-SA"/></w:rPr></w:rPrDefault></w:docDefaults>' +
      st('Normal', 'Normal', '<w:bidi/><w:spacing w:after="120" w:line="320" w:lineRule="auto"/><w:jc w:val="left"/>', '', 1) +
      st('Title', 'Title', '<w:bidi/><w:spacing w:after="200"/><w:jc w:val="center"/>', B + '<w:color w:val="0A2350"/>' + sz(44)) +
      st('Heading1', 'heading 1', '<w:keepNext/><w:pBdr><w:bottom w:val="single" w:sz="8" w:space="2" w:color="E0A526"/></w:pBdr><w:bidi/><w:spacing w:before="320" w:after="120"/><w:jc w:val="left"/><w:outlineLvl w:val="0"/>', B + '<w:color w:val="0A2350"/>' + sz(36)) +
      st('Heading2', 'heading 2', '<w:keepNext/><w:bidi/><w:spacing w:before="200" w:after="80"/><w:jc w:val="left"/><w:outlineLvl w:val="1"/>', B + '<w:color w:val="1E4FA8"/>' + sz(32)) +
      st('Quote', 'Quote', '<w:pBdr><w:right w:val="single" w:sz="18" w:space="8" w:color="E0A526"/></w:pBdr><w:bidi/><w:ind w:left="284"/>', '') +
      st('Item', 'List Item', '<w:bidi/><w:ind w:left="425"/>', '') +
      st('LeftLine', 'Date Line', '<w:bidi/><w:jc w:val="right"/>', '') +
      st('Small', 'Small Text', '<w:bidi/><w:spacing w:after="60" w:line="260" w:lineRule="auto"/>', '<w:color w:val="5A6477"/>' + sz(22)) +
      st('FootnoteText', 'footnote text', '<w:bidi/><w:spacing w:after="0" w:line="240" w:lineRule="auto"/>', sz(22)) +
      '<w:style w:type="character" w:styleId="FootnoteReference"><w:name w:val="footnote reference"/><w:rPr><w:vertAlign w:val="superscript"/></w:rPr></w:style></w:styles>';
    var fns = HEAD + '<w:footnotes ' + W + '><w:footnote w:type="separator" w:id="0"><w:p><w:r><w:separator/></w:r></w:p></w:footnote><w:footnote w:type="continuationSeparator" w:id="1"><w:p><w:r><w:continuationSeparator/></w:r></w:p></w:footnote>' +
      notes.map(function (n, i) { return '<w:footnote w:id="' + (i + 2) + '"><w:p><w:pPr><w:pStyle w:val="FootnoteText"/><w:bidi/></w:pPr><w:r><w:rPr><w:rStyle w:val="FootnoteReference"/><w:rtl/></w:rPr><w:footnoteRef/></w:r><w:r><w:rPr><w:rtl/></w:rPr>' + text(' ' + n) + '</w:r></w:p></w:footnote>'; }).join('') + '</w:footnotes>';
    var foot = HEAD + '<w:ftr ' + W + '><w:p><w:pPr><w:pStyle w:val="Small"/><w:bidi/><w:jc w:val="center"/></w:pPr><w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>';
    var doc = HEAD + '<w:document ' + W + '><w:body>' + body + '<w:sectPr><w:footerReference w:type="default" r:id="rId3"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1418" w:right="1418" w:bottom="1418" w:left="1418" w:header="708" w:footer="708" w:gutter="0"/><w:bidi/></w:sectPr></w:body></w:document>';
    var R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/', PR = '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">';
    var CT = 'application/vnd.openxmlformats-officedocument.wordprocessingml.';
    return zip([
      ['[Content_Types].xml', HEAD + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="' + CT + 'document.main+xml"/><Override PartName="/word/styles.xml" ContentType="' + CT + 'styles+xml"/><Override PartName="/word/footnotes.xml" ContentType="' + CT + 'footnotes+xml"/><Override PartName="/word/footer1.xml" ContentType="' + CT + 'footer+xml"/></Types>'],
      ['_rels/.rels', HEAD + PR + '<Relationship Id="rId1" Type="' + R + 'officeDocument" Target="word/document.xml"/></Relationships>'],
      ['word/_rels/document.xml.rels', HEAD + PR + '<Relationship Id="rId1" Type="' + R + 'styles" Target="styles.xml"/><Relationship Id="rId2" Type="' + R + 'footnotes" Target="footnotes.xml"/><Relationship Id="rId3" Type="' + R + 'footer" Target="footer1.xml"/>' + links.map(function (l, i) { return '<Relationship Id="lk' + (i + 1) + '" Type="' + R + 'hyperlink" Target="' + X(l) + '" TargetMode="External"/>'; }).join('') + '</Relationships>'],
      ['word/document.xml', doc], ['word/styles.xml', styles], ['word/footnotes.xml', fns], ['word/footer1.xml', foot]
    ]);
  }
  function fname(n) { return String(n || 'مستند').replace(/[\\/:*?"<>|\n]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 90); }
  function save(name, blocks) {
    var a = document.createElement('a'); a.href = URL.createObjectURL(build(blocks)); a.download = fname(name) + '.docx';
    document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 30000);
  }
  // ---- الكتل نفسها للطباعة أو الحفظ PDF، وتأتي الحواشي مرقمة في آخر المستند ----
  function html(blocks) {
    var fn = [], TG = { title: 'h1', h1: 'h2', h2: 'h3' };
    var h = blocks.map(function (b) {
      if (b.k === 'break') return '<div style="break-after:page"></div>';
      var t = TG[b.k] || 'p';
      return '<' + t + ' class="dx-' + (b.k || 'p') + '">' + (b.r || []).map(function (r) {
        var x = X(r.t).replace(/\n/g, '<br>');
        if (r.hl) x = '<mark class="hl ' + r.hl + '">' + x + '</mark>'; if (r.b) x = '<b>' + x + '</b>'; if (r.i) x = '<i>' + x + '</i>';
        if (r.a && /^https?:/.test(r.a)) x = '<a href="' + X(r.a) + '">' + x + '</a>';
        if (r.fn) { fn.push(r.fn); x += '<sup>(' + fn.length + ')</sup>'; } return x;
      }).join('') + '</' + t + '>';
    }).join('');
    return h + (fn.length ? '<h2 class="dx-h1">الإحالات</h2><ol class="dx-fn">' + fn.map(function (n) { return '<li>' + X(n) + '</li>'; }).join('') + '</ol>' : '');
  }
  function print(name, blocks, w) {
    w = w || window.open('', '_blank'); if (!w) return false;
    w.document.open();
    w.document.write('<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><title>' + X(fname(name)) + '</title><link rel="stylesheet" href="/static/report.css"></head><body class="rep rep-page dx">' +
      '<div class="rep-bar"><button onclick="window.print()">طباعة أو حفظ PDF</button><button onclick="window.close()">إغلاق</button></div>' + html(blocks) + '</body></html>');
    w.document.close();
    var go = function () { (w.document.fonts ? w.document.fonts.ready : Promise.resolve()).then(function () { setTimeout(function () { w.focus(); w.print(); }, 300); }); };
    if (w.document.readyState === 'complete') go(); else w.addEventListener('load', go);
    return true;
  }
  // نص عنصر من الصفحة مع فواصل أسطره
  function textOf(el) {
    var c = el.cloneNode(true);
    Array.prototype.forEach.call(c.querySelectorAll('br'), function (b) { b.replaceWith('\n'); });
    Array.prototype.forEach.call(c.querySelectorAll('p,li,tr,h2,h3,h4,div'), function (b) { b.appendChild(document.createTextNode('\n')); });
    Array.prototype.forEach.call(c.querySelectorAll('td,th'), function (b) { b.appendChild(document.createTextNode('\t')); });
    return c.textContent.replace(/[ \t]+\n/g, '\n').replace(/\n{3,}/g, '\n\n').trim();
  }
  window.ALDOCX = { save: save, build: build, html: html, print: print, textOf: textOf };
})();
