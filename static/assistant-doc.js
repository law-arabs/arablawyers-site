/* مستند المساعد: من نتيجة العامل إلى مستند يُعرض ويُعدّل ويُصدّر إلى Word بحواشيه. يستعمله المساعد (/assistant) ولوحة المالك (/owner).
   الكتل كما في docx.js: {k, r:[{t, b, fn}]}، ومعها في الحاشية n رقم المصدر وq اقتباسه للعرض. الشرح: docs/ASSISTANT.md */
(function () {
  'use strict';
  var X = function (s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var HELLO = 'السلام عليكم ورحمة الله وبركاته، وبعد:';
  var COURT = [['p', 'فضيلة رئيس وأعضاء [اسم المحكمة والدائرة]، حفظهم الله'], ['p', HELLO], ['small', 'رقم القضية: [رقم القضية]']];
  var BYE = [['p', 'هذا والله يحفظكم ويرعاكم،'], ['left', 'مقدمه: [الاسم والصفة]'], ['left', 'التاريخ: [التاريخ]']];
  // ما يحيط بالمستند ثابت، لا يكتبه النموذج
  var FRAME = {
    defence: [COURT, BYE], reply: [COURT, BYE], claim: [COURT, BYE], appeal: [COURT, BYE],
    notice: [[['p', 'المكرم: [اسم المرسل إليه وعنوانه]'], ['p', HELLO]], [['p', 'وتقبلوا تحياتنا،'], ['left', '[الاسم والصفة]'], ['left', 'التاريخ: [التاريخ]']]],
    opinion: [[['p', 'السادة: [اسم الموكل] المحترمين'], ['p', HELLO]], [['p', 'بُني هذا الرأي على ما قُدم من وقائع ومستندات، ويتغير بتغيرها.'], ['p', 'شاكرين ومقدرين كريم ثقتكم،'], ['left', '[الاسم والصفة]'], ['left', 'التاريخ: [التاريخ]']]],
    draft: [[], [['p', 'الطرف الأول: [الاسم والتوقيع]'], ['p', 'الطرف الثاني: [الاسم والتوقيع]']]]
  };
  var ASKS = /الطلبات|المطلوب$/, UNIT = /^\s*(?:\d+\s*[-.)–]\s*|[-•]\s*)/;
  var WARN = 'مسودة أعدها الذكاء الاصطناعي من نصوص موقع دليل الحقوق. لا تُستعمل قبل أن يراجعها محامٍ مرخص ويعتمدها.';

  /** هل يُعرض مستندًا قائمًا بذاته؟ مراجعة العقد تعليق على بنوده، ودراسة القضية تقييم داخلي، فلا يُعرضان مستندًا. */
  function is(o) { return !!(o && o.draft && o.task !== 'contract' && o.task !== 'study' && (o.sections || []).length); }
  function build(o) {
    var f = FRAME[o.task] || (o.task === 'revise' && o.was && FRAME[o.was]) || [[], []], S = {}, one = function (x) { return { k: x[0], r: [{ t: x[1] }] }; };
    (o.sources || []).forEach(function (s) { S[s.n] = s; });
    var out = [{ k: 'small', r: [{ t: WARN }] }, { k: 'title', r: [{ t: o.title || o.kind || 'مسودة' }] }].concat(f[0].map(one));
    o.sections.filter(function (s) { return s.kind !== 'contrary'; }).forEach(function (s) {
      if (s.heading) out.push({ k: 'h1', r: [{ t: s.heading }] });
      var asks = ASKS.test(s.heading || '');
      s.paragraphs.forEach(function (p, i) {
        var seen = {}, m = !asks && /^((?:الدفع|السبب|الطلب|المسألة|البند) [^:]{2,90}:)([\s\S]*)$/.exec(p.text), r = [];
        if (asks) r.push({ t: (i + 1) + '. ' + p.text.replace(UNIT, '') }); else if (m) r.push({ t: m[1], b: 1 }, { t: m[2] }); else r.push({ t: p.text });
        // الوقائع من كلام المستخدم، فلا حاشية لها
        p.cites.forEach(function (c) { var s = S[c.n]; if (!s || s.kind === 'text' || s.kind === 'contract' || seen[c.n]) return; seen[c.n] = 1; r.push({ t: '', fn: s.title + (s.status ? '، ' + s.status : ''), n: c.n, q: c.quote }); });
        out.push({ k: asks ? 'li' : 'p', r: r });
      });
    });
    return out.concat(f[1].map(one));
  }
  var TAGS = { title: 'h2', h1: 'h3', h2: 'h4' };
  function html(blocks) {
    return blocks.map(function (b) {
      var t = TAGS[b.k] || 'p';
      return '<' + t + ' data-k="' + X(b.k || 'p') + '">' + (b.r || []).map(function (r) {
        if (r.fn) return '<sup contenteditable="false"><button type="button" class="ask-c" data-n="' + X(r.n || '') + '" data-q="' + X(r.q || '') + '" data-fn="' + X(r.fn) + '" title="' + X(r.fn) + '">' + X(r.n || '※') + '</button></sup>';
        var x = X(r.t).replace(/\n/g, '<br>').replace(/(\[[^\[\]]{2,160}\])/g, '<mark>$1</mark>');
        return r.b ? '<b>' + x + '</b>' : x;
      }).join('') + '</' + t + '>';
    }).join('');
  }
  /** يقرأ المستند من الصفحة بعد تعديله، وحواشيه في مواضعها. */
  function read(el) {
    var out = [];
    function runs(node, r, b) {
      Array.prototype.forEach.call(node.childNodes, function (c) {
        if (c.nodeType === 3) { if (c.nodeValue) { var l = r[r.length - 1]; if (l && !l.fn && !!l.b === !!b) l.t += c.nodeValue; else r.push(b ? { t: c.nodeValue, b: 1 } : { t: c.nodeValue }); } return; }
        if (c.nodeType !== 1) return;
        var s = c.nodeName === 'SUP' && c.querySelector('[data-fn]');
        if (s) r.push({ t: '', fn: s.getAttribute('data-fn'), n: +s.getAttribute('data-n') || 0, q: s.getAttribute('data-q') });
        else if (c.nodeName === 'BR') { var p = r[r.length - 1]; if (p && !p.fn) p.t += '\n'; else r.push({ t: '\n' }); }
        else runs(c, r, b || /^(?:B|STRONG)$/.test(c.nodeName));
      });
      return r;
    }
    Array.prototype.forEach.call(el.childNodes, function (n) {
      if (n.nodeType === 3) { if (n.nodeValue.trim()) out.push({ k: 'p', r: [{ t: n.nodeValue }] }); return; }
      if (n.nodeType !== 1) return;
      var r = runs(n, [], false), t = r.map(function (x) { return x.t + (x.fn ? '.' : ''); }).join('');
      if (t.trim()) out.push({ k: n.getAttribute('data-k') || 'p', r: r });
    });
    return out;
  }
  function plain(blocks) { return blocks.map(function (b) { return b.r.map(function (r) { return r.t; }).join('').trim(); }).filter(Boolean).join('\n\n'); }
  /** نص للمسودة يُرسل عند طلب تعديلها: بلا الديباجة والخاتمة والتنبيه، فالموقع يعيدها. */
  function core(blocks) {
    var a = blocks.findIndex(function (b) { return b.k === 'h1'; }), z = blocks.length;
    while (z > 0 && !/^(?:li|h1)$/.test(blocks[z - 1].k) && blocks.some(function (b) { return b.k === 'li'; })) z--;
    return a < 0 ? plain(blocks) : plain([blocks.find(function (b) { return b.k === 'title'; })].filter(Boolean).concat(blocks.slice(a, z)));
  }
  function each(blocks, fn) { return blocks.map(function (b) { return { k: b.k, r: b.r.map(function (r) { var x = {}; for (var k in r) x[k] = r[k]; x.t = fn(x.t); return x; }) }; }); }
  window.ALDRAFT = { is: is, build: build, html: html, read: read, plain: plain, core: core, each: each };
})();
