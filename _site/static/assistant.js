/* صفحة المساعد الذكي (/assistant) — الطلحي للمحاماة. الشرح: docs/ASSISTANT.md
   الترتيب ملزم: يُحجب ما يدل على الأشخاص داخل المتصفح (redact.js)، ثم يراجعه المستخدم ويقرّ، ثم يُرسل.
   جدول الأسماء المحجوبة يبقى في ذاكرة الصفحة ولا يُرسل ولا يُحفظ، ويُستعمل لإعادة الأسماء إلى المسودة بعد وصولها. */
(function () {
  'use strict';
  var A = window.ALASK || {}, box = document.getElementById('al-ask'); if (!box) return;
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var $ = function (q, r) { return (r || box).querySelector(q); }, all = function (q, r) { return Array.prototype.slice.call((r || box).querySelectorAll(q)); };
  var C = null, user = null, pro = false, office = false, cur = 'ask', laws = null, last = null;

  var FACTS = { k: 'facts', t: 'الوقائع والطلبات', rows: 9, max: 30000, req: 1, ph: 'اكتب الوقائع بترتيبها الزمني، وما لديك من مستندات، وما تطلبه.' };
  var SIDE = { k: 'side', t: 'الطرف الذي نمثله', line: 1, ph: 'مثال: المؤجر' };
  var TASKS = [
    { id: 'ask', t: 'اسأل عن نظام', go: 'السؤال', f: [{ k: 'question', t: 'سؤالك', rows: 4, max: 2000, req: 1, ph: 'مثال: ما مدة الإشعار عند إنهاء عقد العمل غير محدد المدة؟' }, { k: 'detail', t: 'أريد جوابًا مفصلًا بالشروط والاستثناءات والأحكام', chk: 1 }],
      ex: ['ما مدة فترة التجربة وهل يجوز تمديدها؟', 'متى يسقط حق الشفعة؟', 'ما ميعاد رفع دعوى بطلان حكم التحكيم؟'] },
    { id: 'summary', t: 'حلّل وثيقة', go: 'التحليل', f: [{ k: 'text', t: 'ارفع عقدًا أو حكمًا أو خطابًا، أو الصق نصه', rows: 6, max: 120000, file: 1 }, { k: 'law', t: 'أو اختر نظامًا أو لائحة من المكتبة', law: 1 }, { k: 'question', t: 'سؤال محدد عن الوثيقة (اختياري)', line: 1 }] },
    { id: 'compare', t: 'قارن مشروعًا بنظام', go: 'المقارنة', f: [{ k: 'law', t: 'النظام القائم', law: 1, req: 1 }, { k: 'text', t: 'نص المشروع', rows: 7, max: 120000, file: 1, req: 1 }] },
    { id: 'contract', pro: 1, t: 'راجع عقدًا', go: 'المراجعة', f: [SIDE, { k: 'text', t: 'نص العقد', rows: 9, max: 120000, file: 1, req: 1 }] },
    { id: 'reply', pro: 1, t: 'مذكرة رد', go: 'الصياغة', f: [SIDE, { k: 'text', t: 'مذكرة الخصم', rows: 6, max: 120000, file: 1 }, FACTS] },
    { id: 'claim', pro: 1, t: 'صحيفة دعوى', go: 'الصياغة', f: [{ k: 'kind', t: 'نوع الدعوى', line: 1, ph: 'مثال: مطالبة بأجرة' }, FACTS] },
    { id: 'draft', pro: 1, t: 'صياغة عقد', go: 'الصياغة', f: [{ k: 'kind', t: 'نوع العقد', line: 1, req: 1, ph: 'مثال: عقد توريد' }, SIDE, { k: 'facts', t: 'بيانات العقد', rows: 9, max: 30000, req: 1, ph: 'الالتزامات، والمقابل، والمدد، وما يهمك تضمينه.' }] }
  ];
  var STAGE = { search: 'يبحث في الأنظمة والأحكام والقرارات…', write: 'يصوغ الجواب من النصوص التي وجدها…', verify: 'يطابق كل استشهاد بنصه الأصلي…' };
  // رفع الوثائق للعموم يتبع upload في content/assistant.json، والعامل يفرضه أيضًا
  var docs = function () { return pro || A.upload; };
  var fields = function (x) { return x.f.filter(function (f) { return docs() || !f.file; }); };
  var tasks = function () { return TASKS.filter(function (x) { return (pro || !x.pro) && (docs() || !x.f.some(function (f) { return f.file && f.req; })); }); };
  var most = function (f) { return f.file && !pro && A.text ? Math.min(f.max, A.text) : f.max; };
  var task = function () { return TASKS.filter(function (x) { return x.id === cur; })[0]; };

  // ---------- النموذج ----------
  function form(values) {
    values = values || {};
    var T = task();
    box.innerHTML = '<div class="ask-tabs" role="tablist">' + tasks().map(function (x) {
      return '<button type="button" role="tab" aria-selected="' + (x.id === cur) + '" data-t="' + x.id + '">' + (x.id === 'summary' && !docs() ? 'لخّص نظامًا' : x.t) + (x.pro ? '<small>للمحامي</small>' : '') + '</button>'; }).join('') + '</div>' +
      '<form class="ask-f" novalidate>' + fields(T).map(function (f) {
        var id = 'ask-' + f.k, v = values[f.k] || '';
        if (f.chk) return '<label class="chk"><input type="checkbox" name="' + f.k + '"' + (v ? ' checked' : '') + '> ' + f.t + '</label>';
        var lab = '<label for="' + id + '">' + (docs() ? f.t : f.t.replace(/^أو /, '')) + '</label>';
        if (f.law) return lab + '<input id="' + id + '" name="law" list="ask-laws" autocomplete="off" placeholder="اكتب جزءًا من اسم النظام" value="' + esc(v) + '"><datalist id="ask-laws"></datalist>';
        if (f.line) return lab + '<input id="' + id + '" name="' + f.k + '" maxlength="200" placeholder="' + esc(f.ph || '') + '" value="' + esc(v) + '">';
        return lab + '<textarea id="' + id + '" name="' + f.k + '" rows="' + f.rows + '" maxlength="' + most(f) + '" placeholder="' + esc(f.ph || '') + '">' + esc(v) + '</textarea>' +
          (f.file ? '<div class="ask-up"><label class="btn ghost sm">رفع ملف PDF أو Word<input type="file" class="vh" accept=".pdf,.docx,.txt" data-for="' + id + '"></label><span role="status">يُقرأ الملف في متصفحك، ولا يُرفع إلينا.</span></div>' : '');
      }).join('') + (T.pro ? '' : cur !== 'ask' && docs() ? '<p class="note">الوثائق تحمل غالبًا أسماء أطراف آخرين. تُحجب في متصفحك، ثم تراجع النص كله قبل إرساله. لا ترفع وثيقة ممنوعًا إفشاؤها، ولا ما فيه بيانات صحية أو جنائية أو ائتمانية تخص شخصًا.</p>' : '<p class="note">لا تكتب اسمًا ولا رقم هوية، ولا بيانات صحية أو جنائية تخص شخصًا، ولا تفاصيل نادرة تدل على صاحبها. اسأل عن الحكم العام.</p>') + (T.ex ? '<p class="ask-ex">' + T.ex.map(function (e) { return '<button type="button">' + e + '</button>'; }).join('') + '</p>' : '') +
      '<p class="ask-msg" role="alert"></p><button type="submit" class="btn">متابعة</button></form>';
    all('.ask-tabs button').forEach(function (b) { b.onclick = function () { cur = b.dataset.t; last = null; form(); }; });
    all('.ask-ex button').forEach(function (b) { b.onclick = function () { $('textarea').value = b.textContent; $('textarea').focus(); }; });
    all('input[type=file]').forEach(function (i) { i.onchange = function () { readFile(i); }; });
    if ($('#ask-laws')) fillLaws();
    $('form').onsubmit = function (e) { e.preventDefault(); collect(); };
  }
  function fillLaws() {
    (laws ? Promise.resolve(laws) : fetch('/ls/meta.json').then(function (r) { return r.json(); }).then(function (m) { laws = {}; m.laws.forEach(function (L) { laws[L[1]] = L[0]; }); return laws; }))
      .then(function (m) { var d = $('#ask-laws'); if (d) d.innerHTML = Object.keys(m).map(function (t) { return '<option value="' + esc(t) + '">'; }).join(''); }).catch(function () {});
  }
  function say(t) { var m = $('.ask-msg'); if (m) m.textContent = t; }
  function collect() {
    var T = task(), v = {}, miss = null;
    fields(T).forEach(function (f) { var el = $('[name="' + f.k + '"]'); v[f.k] = f.chk ? el.checked : el.value.trim(); if (f.req && !v[f.k] && !miss) miss = f; });
    if (miss) return say('أكمل حقل «' + miss.t + '».');
    if (v.law && !(laws && laws[v.law])) return say('اختر النظام من القائمة كما يظهر فيها.');
    if (cur === 'summary' && !v.law && !v.text) return say(docs() ? 'ارفع الوثيقة أو الصق نصها، أو اختر نظامًا من المكتبة.' : 'اختر نظامًا من المكتبة.');
    if (cur === 'summary' && v.law && v.text) return say('اختر واحدًا: الوثيقة المرفوعة، أو نظام المكتبة.');
    if (cur === 'ask' && v.question.length < 6) return say('اكتب السؤال كاملًا.');
    // المفردات شرط: بلا تحميلها يفوت الحجبَ أكثر الأسماء، فلا نعرض المراجعة
    words().then(function () { review(v, []); }, function () { say('تعذر تحميل أداة حجب الأسماء. تحقق من الاتصال ثم أعد المحاولة.'); });
  }
  var ready = null;
  function words() {
    return ready = ready || fetch('/static/redact-vocab.txt?v=' + (A.v || '')).then(function (r) { if (!r.ok) throw 0; return r.text(); }).then(Redact.vocab).catch(function (e) { ready = null; throw e; });
  }

  // ---------- مراجعة ما سيُرسل ----------
  function review(v, manual, keep) {
    keep = keep || {};
    var T = task(), keys = T.f.filter(function (f) { return !f.chk && !f.law && v[f.k]; }), SEP = '\n\u2063\n';
    // تُحجب الحقول كلها معًا حتى يأخذ الاسم الواحد البديل نفسه فيها
    var r = Redact.run(keys.map(function (f) { return v[f.k]; }).join(SEP), { manual: manual });
    var text = r.text.replace(/\[[^\[\]\d]{2,14}\d+\]/g, function (k) { return keep[r.map[k]] ? r.map[k] : k; });
    var parts = text.split(SEP), n = (text.match(/\[[^\[\]\d]{2,14}\d+\]/g) || []).length;
    box.innerHTML = '<section class="ask-rev"><h2>راجع ما سيُرسل</h2>' +
      '<p>' + (n ? 'حجبنا في متصفحك ما بدا أنه اسم أو بيان يدل على شخص، ومعه كل كلمة غير معتادة. <b>وقد يفوت الحجب اسمًا</b>، فاقرأ النص كاملًا، وحدّد ما بقي ثم اضغط «احجب المحدد». واضغط على أي بديل لإظهاره إن حُجب خطأً.' : 'لم نجد في النص ما يدل على شخص. <b>وقد يفوت الحجب اسمًا</b>، فإن بقي فيه اسم أو بيان فحدّده ثم اضغط «احجب المحدد».') + '</p>' +
      keys.map(function (f, i) { return '<h3>' + f.t + '</h3><div class="ask-tx" tabindex="0">' + mark(parts[i] || '', r.map) + '</div>'; }).join('') +
      (v.law ? '<p><b>النظام:</b> ' + esc(v.law) + '</p>' : '') +
      '<div class="ask-acts"><button type="button" class="btn ghost sm" data-a="hide">احجب المحدد</button><button type="button" class="btn ghost sm" data-a="edit">تعديل النص</button></div>' +
      '<p class="note">يُرسل النص الظاهر أعلاه وحده إلى نموذج الذكاء الاصطناعي Claude من شركة Anthropic خارج المملكة لإعداد الجواب. لا نحفظ سؤالك ولا الجواب، ولا تُرسل الأسماء المحجوبة ولا بريدك.' + (A.live ? ' التفاصيل في <a href="/privacy" target="_blank" rel="noopener">سياسة الخصوصية</a>.' : '') + '</p>' +
      '<label class="chk"><input type="checkbox" id="ask-ok"> راجعت النص، وليس فيه ما يدل على شخص بعينه ولا بيانات صحية أو جنائية تخصه.</label>' +
      '<p class="ask-msg" role="alert"></p><button type="button" class="btn" data-a="send">إرسال</button></section>';
    $('[data-a=edit]').onclick = function () { form(v); };
    $('[data-a=hide]').onclick = function () {
      var s = String(window.getSelection()).trim();
      if (s.length < 2 || /[\[\]]/.test(s)) return say('حدّد الكلمة بالمؤشر أو باللمس أولًا.');
      delete keep[s]; review(v, manual.concat([s]), keep);
    };
    all('.ask-tx button').forEach(function (b) { b.onclick = function () { var val = r.map[b.textContent]; keep[val] = 1; review(v, manual.filter(function (m) { return m !== val; }), keep); }; });
    $('[data-a=send]').onclick = function () {
      if (!$('#ask-ok').checked) return say('أكّد أنك راجعت النص.');
      var left = Redact.leaks(text);
      if (left.length) return say('بقي في النص بيان لا يجوز إرساله: ' + left.join('، ') + '.');
      var body = { task: cur };
      keys.forEach(function (f, i) { body[f.k] = parts[i]; });
      if (v.detail) body.detail = true;
      if (v.law) body.ref = { law: laws[v.law] };
      last = { v: v, map: r.map, body: body };
      send(body);
    };
    box.scrollIntoView({ block: 'start' });
  }
  function mark(t, map) {
    return esc(t).replace(/\[[^\[\]\d]{2,14}\d+\]/g, function (k) { return map[k] ? (/^\[(?:هوية|جوال|حساب|بريد|جواز|رقم|عنوان|لوحة)/.test(k) ? '<mark>' + k + '</mark>' : '<button type="button" title="إظهار">' + k + '</button>') : k; });
  }

  // ---------- الإرسال ----------
  function send(body) {
    var T = task();
    box.innerHTML = '<section class="ask-wait" aria-live="polite"><span class="ask-spin" aria-hidden="true"></span><p>' + STAGE.search + '</p></section>';
    var p = $('.ask-wait p');
    user.getIdToken().then(function (tok) {
      return fetch(A.endpoint + '/v1/run', { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + tok }, body: JSON.stringify(body) });
    }).then(function (r) {
      if (!r.ok) return r.json().then(function (x) { throw { msg: x.error }; }, function () { throw {}; });
      var rd = r.body.getReader(), dec = new TextDecoder(), buf = '', out = null;
      return (function pump() {
        return rd.read().then(function (x) {
          buf += dec.decode(x.value || new Uint8Array(), { stream: !x.done });
          var L = buf.split('\n'); buf = L.pop();
          L.forEach(function (l) { if (!l) return; var o = JSON.parse(l); if (o.error) throw { msg: o.error }; if (o.stage) p.textContent = STAGE[o.stage] || ''; if (o.result) out = o.result; });
          if (!x.done) return pump();
          if (!out) throw {};
          return out;
        });
      })();
    }).then(function (o) { result(o, T); }).catch(function (e) {
      box.innerHTML = '<section class="ask-rev"><p role="alert">' + esc((e && e.msg) || 'تعذر إتمام الطلب الآن. تحقق من الاتصال ثم أعد المحاولة.') + '</p><button type="button" class="btn">رجوع</button></section>';
      $('button').onclick = function () { form(last && last.v); };
    });
  }

  // ---------- الجواب ----------
  var TAG = { high: 'خطر مرتفع', medium: 'خطر متوسط', low: 'خطر منخفض', 'new': 'جديد', changed: 'تغيّر حكمه', removed: 'لم يرد في المشروع', same: 'باقٍ كما هو' };
  var KIND = { article: 'مادة نظامية', judgment: 'حكم قضائي', order: 'قرار أو تعميم', principle: 'مبدأ قضائي', codex: 'مدونة قرارات', contract: 'النص المرفوع', text: 'الوقائع', absent: 'نتيجة بحث' };
  function result(o, T) {
    var back = function (s) { return esc(Redact.restore(s, last.map)); };
    var draft = o.draft, h = '<section class="ask-out' + (draft ? ' draft' : '') + '">';
    // التنبيه أول الجواب لا آخره، ومعه الطريق إلى المحامي
    h += '<aside class="ask-warn"><p>' + (draft
      ? '<b>مسودة داخلية للمحامي.</b> أعدها الذكاء الاصطناعي، ولا تُودع ولا تُسلَّم إلى موكل قبل أن يراجعها محامٍ مرخص ويعتمدها.'
      : '<b>معلومة نظامية عامة أعدها الذكاء الاصطناعي.</b> ليست استشارة ولا رأيًا في حالتك، وقد يقع فيها خطأ، فراجع النص الأصلي بالروابط.') + '</p>' +
      (draft ? '' : '<a class="btn sm" href="/request?s=opinion">اطلب رأيًا مكتوبًا</a>') + '</aside>';
    if (o.personal && !draft) h += '<p class="ask-per">سؤالك عن حالة بعينها. المعروض هنا هو الحكم العام في النصوص، وتطبيقه على وقائعك يحتاج إلى محامٍ يطّلع عليها.</p>';
    if (o.message) h += '<p class="ask-none">' + esc(o.message) + '</p>';
    if (o.title) h += '<h2>' + back(o.title) + '</h2>';
    h += (o.sections || []).map(function (s) {
      return '<div class="ask-sec' + (s.kind === 'contrary' ? ' contrary' : '') + '">' + (s.kind === 'contrary' ? '<h3>اتجاه مخالف' + (s.heading ? ': ' + back(s.heading) : '') + '</h3>' : s.heading ? '<h3>' + back(s.heading) + '</h3>' : '') +
        s.paragraphs.map(function (p) {
          return '<div class="ask-p">' + (p.tag ? '<span class="ask-tag t-' + p.tag + '">' + (TAG[p.tag] || '') + '</span>' : '') + '<p>' + back(p.text) + ' ' +
            p.cites.map(function (c) { return '<button type="button" class="ask-c" aria-expanded="false" aria-label="المصدر ' + c.n + '" data-q="' + esc(c.quote) + '" data-n="' + c.n + '">' + c.n + '</button>'; }).join('') + '</p>' +
            (p.strength && p.strength.label ? '<small class="ask-s s-' + p.strength.level + '">' + esc(p.strength.label) + '</small>' : '') + '</div>';
        }).join('') + '</div>';
    }).join('');
    if ((o.gaps || []).length) h += '<div class="ask-gaps"><h3>' + (draft ? 'ما ينقص المسودة' : 'ما لم نجد له سندًا') + '</h3><ul>' + o.gaps.map(function (g) { return '<li>' + back(g) + '</li>'; }).join('') + '</ul></div>';
    if (o.dropped) h += '<p class="ask-drop">حُذف من الجواب ما لم يجتز مطابقة النص الأصلي (' + (o.dropped === 1 ? 'فقرة واحدة' : o.dropped === 2 ? 'فقرتان' : o.dropped + (o.dropped < 11 ? ' فقرات' : ' فقرة')) + ').</p>';
    if ((o.tools || []).length) h += '<p class="ask-tools">' + o.tools.map(function (t) { return '<a class="btn ghost sm" href="' + esc(t.url) + '">' + esc(t.title) + '</a>'; }).join(' ') + '</p>';
    if ((o.sources || []).length) h += '<div class="ask-src"><h3>المصادر</h3><ol>' + o.sources.map(function (s) {
      return '<li id="ask-s' + s.n + '" value="' + s.n + '">' + (s.url ? '<a href="' + esc(s.url) + '" target="_blank" rel="noopener">' + esc(s.title) + '</a>' : esc(s.title)) + ' <small>' + KIND[s.kind] + (s.sub ? ' · ' + esc(s.sub) : '') + '</small>' +
        (s.status ? '<span class="ask-st">' + esc(s.status) + '</span>' : '') + (s.origin || s.checked ? '<small>' + (s.origin ? 'نقلًا عن ' + esc(s.origin) : '') + (s.checked ? (s.origin ? '، ' : '') + 'آخر تحديث للنسخة ' + esc(s.checked) : '') + '</small>' : '') + '</li>'; }).join('') + '</ol></div>';
    h += '<div class="ask-acts"><button type="button" class="btn sm" data-a="new">' + (cur === 'ask' ? 'سؤال جديد' : 'طلب جديد') + '</button>' +
      (o.sections && o.sections.length ? '<button type="button" class="btn ghost sm" data-a="copy">نسخ</button>' + (draft || cur === 'summary' ? '<button type="button" class="btn ghost sm" data-a="word">تنزيل Word</button>' + (draft && office ? '<button type="button" class="btn ghost sm" data-a="office">احفظ في مسودات المكتب</button>' : '') : '') : '') + '</div>';
    if (cur === 'summary') h += '<form class="ask-f ask-more"><label for="ask-fu">اسأل عن الوثيقة نفسها</label><input id="ask-fu" maxlength="500"><p class="ask-msg" role="alert"></p><button class="btn sm">متابعة</button></form>';
    box.innerHTML = h + '</section>';
    all('.ask-c').forEach(function (b) { b.onclick = function () { quote(b, o); }; });
    $('[data-a=new]').onclick = function () { last = null; form(); };
    if ($('[data-a=copy]')) $('[data-a=copy]').onclick = function () { var b = this; navigator.clipboard.writeText(plain(o)).then(function () { b.textContent = 'نُسخ'; }, function () { b.textContent = 'تعذر النسخ'; }); };
    if ($('[data-a=word]')) $('[data-a=word]').onclick = function () { word(o, T); };
    if ($('[data-a=office]')) $('[data-a=office]').onclick = function () {
      var src = (o.sources || []).filter(function (s) { return s.url; }).map(function (s) { return { t: s.title, u: s.url }; });
      try { sessionStorage.setItem('al_office_draft', JSON.stringify({ title: Redact.restore(o.title || T.t, last.map), text: plain(o), src: src })); location.href = '/office#drafts'; } catch (e) { this.textContent = 'تعذر الحفظ'; }
    };
    if ($('.ask-more')) $('.ask-more').onsubmit = function (e) { e.preventDefault(); var q = $('#ask-fu').value.trim(); if (q.length < 6) return say('اكتب السؤال كاملًا.'); var v = {}; for (var k in last.v) v[k] = last.v[k]; v.question = q; review(v, []); };
    box.scrollIntoView({ block: 'start' });
  }
  function quote(b, o) {
    var p = b.closest('.ask-p'), old = $('.ask-q', p), on = b.getAttribute('aria-expanded') === 'true';
    if (old) old.remove();
    all('.ask-c', p).forEach(function (x) { x.setAttribute('aria-expanded', 'false'); });
    if (on) return;
    var s = o.sources.filter(function (x) { return x.n === +b.dataset.n; })[0];
    b.setAttribute('aria-expanded', 'true');
    p.insertAdjacentHTML('beforeend', '<blockquote class="ask-q">"' + esc(b.dataset.q) + '"<cite>' + (s.url ? '<a href="' + esc(s.url) + '" target="_blank" rel="noopener">' + esc(s.title) + '</a>' : esc(s.title)) + '</cite>' + (s.status ? '<span class="ask-st">' + esc(s.status) + '</span>' : '') + '</blockquote>');
  }
  var headline = function (o) { return o.draft ? 'مسودة داخلية أعدها الذكاء الاصطناعي، ولا تُستعمل قبل مراجعة محامٍ مرخص واعتمادها.' : 'معلومة نظامية عامة أعدها الذكاء الاصطناعي، وليست استشارة. الطلحي للمحاماة، arablawyers.xyz'; };
  function plain(o) {
    var back = function (s) { return Redact.restore(s, last.map); };
    return [headline(o), o.title && back(o.title)].concat(o.sections.map(function (s) { return (s.heading ? back(s.heading) + '\n' : '') + s.paragraphs.map(function (p) { return back(p.text) + ' ' + p.cites.map(function (c) { return '[' + c.n + ']'; }).join(''); }).join('\n'); }))
      .concat(o.gaps.length ? [(o.draft ? 'ما ينقص المسودة' : 'ما لم نجد له سندًا') + ':\n' + o.gaps.map(back).join('\n')] : []).concat(['المصادر:\n' + o.sources.map(function (s) { return s.n + '. ' + s.title + (s.status ? ' (' + s.status + ')' : '') + (s.url ? ' ' + s.url : ''); }).join('\n')]).filter(Boolean).join('\n\n');
  }
  function word(o, T) {
    var html = '<html dir="rtl"><head><meta charset="utf-8"><style>body{font-family:"Traditional Arabic",Arial;font-size:16pt;direction:rtl;text-align:right}</style></head><body>' + plain(o).split('\n').map(function (l) { return '<p>' + esc(l) + '</p>'; }).join('') + '</body></html>';
    var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['\ufeff' + html], { type: 'application/msword' })); a.download = (o.draft ? T.t + ' (مسودة)' : 'ملخص الوثيقة') + '.doc'; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 5000);
  }

  // ---------- قراءة الملفات داخل المتصفح ----------
  function readFile(input) {
    var f = input.files[0], st = input.closest('.ask-up').querySelector('[role=status]'), ta = document.getElementById(input.dataset.for);
    if (!f) return;
    if (f.size > 25e6) { st.textContent = 'الملف أكبر من 25 ميغابايت.'; return; }
    st.textContent = 'تجري قراءة الملف…';
    var ext = (f.name.match(/\.(\w+)$/) || [])[1];
    (/^pdf$/i.test(ext) ? pdf(f) : /^docx$/i.test(ext) ? docx(f) : /^txt$/i.test(ext) ? f.text() : Promise.reject({ msg: 'الصيغ المقبولة: PDF وDOCX وTXT.' })).then(function (t) {
      // التطويل، والهمزة المقدمة على اللام في ملفات PDF («اإللكترونية» ← «الإلكترونية»)
      t = t.replace(/[\u0640\u0000]/g, '').replace(/ا([أإآ])ل/g, 'ال$1').replace(/[ \t]+/g, ' ').replace(/\n{3,}/g, '\n\n').trim();
      if (t.length < 30) throw { msg: 'لا نص في الملف. الأرجح أنه صورة ممسوحة، فالصق النص يدويًا.' };
      // ملف خطه لا يحمل حروفه كاملة يخرج نصه مختلًا، والتحليل عليه يضلل
      return words().then(function () { return Redact.share(t); }, function () { return 1; }).then(function (s) {
        if (s < 0.75) throw { msg: 'نص هذا الملف لا يُقرأ سليمًا بسبب خطه. ارفع نسخة Word، أو الصق النص.' };
        return t;
      });
    }).then(function (t) {
      var cut = t.length > ta.maxLength;
      ta.value = t.slice(0, ta.maxLength);
      st.textContent = 'قُرئ الملف' + (cut ? '، وأُخذ منه أول ' + ta.maxLength.toLocaleString('en') + ' حرف فقط.' : /^pdf$/i.test(ext) ? '. قد يختل ترتيب بعض الكلمات في ملفات PDF، فراجع النص قبل المتابعة.' : '. راجع النص قبل المتابعة.');
    }).catch(function (e) { st.textContent = (e && e.msg) || 'تعذرت قراءة الملف. الصق النص يدويًا.'; }).then(function () { input.value = ''; });
  }
  function pdf(f) {
    return Promise.all([import('/static/vendor/pdfjs/pdf.min.mjs'), f.arrayBuffer()]).then(function (x) {
      x[0].GlobalWorkerOptions.workerSrc = '/static/vendor/pdfjs/pdf.worker.min.mjs';
      return x[0].getDocument({ data: x[1], isEvalSupported: false }).promise;
    }).then(function (d) {
      var out = [], n = Math.min(d.numPages, 150), i = 1;
      return (function next() {
        if (i > n) return out.join('\n');
        return d.getPage(i++).then(function (p) { return p.getTextContent({ disableNormalization: true }); }).then(function (c) {
          out.push(logical(lines(c.items)).normalize('NFKC')); return next();
        });
      })();
    });
  }
  // مقاطع السطر الواحد ترد في الملف بأي ترتيب، فيُرتب كل سطر بمواضعه: من اليمين إن كان عربيًا، والأرقام واللاتينية المتجاورة من اليسار
  function lines(items) {
    var L = [], cur = null, all = '';
    items.forEach(function (t) {
      var y = t.transform[5], h = Math.abs(t.transform[3]) || t.height || 10, x = t.transform[4];
      if (t.str.replace(/[\s\u064B-\u0652\u0670]/g, '')) { // التشكيل المنفرد لا يُعد سطرًا
        if (!t.width && !/[\u0600-\u06FF\uFB50-\uFEFF]/.test(t.str)) return; // رمز بلا عرض ولا حرف: زخرفة خط
        if (!cur || Math.abs(cur.y - y) > Math.max(cur.h, h) * 0.45) L.push(cur = { y: y, h: h, a: [] });
        cur.a.push({ s: t.str, x: x, e: x + t.width, h: h }); all += t.str;
      }
    });
    var ar = /[\u0600-\u06FF\uFB50-\uFEFF]/, rtl = (all.match(/[\u0600-\u06FF\uFB50-\uFEFF]/g) || []).length > (all.match(/[A-Za-z]/g) || []).length;
    return L.map(function (l) {
      var a = l.a.sort(function (p, q) { return rtl ? q.e - p.e || q.x - p.x : p.x - q.x; }), out = '', i = 0, prev = null;
      if (rtl) a = a.reduce(function (r, it) { // المقاطع اللاتينية المتتالية تُقرأ من اليسار
        var g = r[r.length - 1], n = !ar.test(it.s) && /[0-9A-Za-z]/.test(it.s);
        if (n && g && g.n && g.x - it.e < it.h * 0.15) { g.s = it.s + g.s; g.x = it.x; } else r.push({ s: it.s, x: it.x, e: it.e, h: it.h, n: n });
        return r;
      }, []);
      for (; i < a.length; i++) {
        var gap = prev ? (rtl ? prev.x - a[i].e : a[i].x - prev.e) : 0;
        out += (prev && gap > a[i].h * 0.12 ? ' ' : '') + a[i].s; prev = a[i];
      }
      // بعض البرامج تكتب القوس بصورته المعكوسة في السطر العربي
      var b = out.replace(/[^()]/g, '');
      return rtl && /^(?:\)\()+$/.test(b) ? out.replace(/[()]/g, function (c) { return c === '(' ? ')' : '('; }) : out;
    }).join('\n');
  }
  // بعض ملفات PDF تُستخرج حروفها معكوسة. العلامة: «ال» في أواخر الكلمات لا في أوائلها، فيُقلب كل سطر وتبقى الأرقام واللاتينية على ترتيبها
  function logical(t) {
    var n = t.normalize('NFKC'), good = (n.match(/(^|\s)[وفبك]?ال[\u0621-\u064A]{2}/g) || []).length, bad = (n.match(/[\u0621-\u064A]{2}لا[وفبك]?(?=\s|$)/g) || []).length;
    if (bad <= good) return t;
    return t.split('\n').map(function (l) { return Array.from(l).reverse().join('').replace(/[0-9A-Za-z\u0660-\u0669][0-9A-Za-z\u0660-\u0669.,\/:@-]*[0-9A-Za-z\u0660-\u0669]/g, function (r) { return r.split('').reverse().join(''); }).replace(/[()\[\]]/g, function (c) { return { '(': ')', ')': '(', '[': ']', ']': '[' }[c]; }); }).join('\n');
  }
  // DOCX: ملف مضغوط، يُقرأ منه word/document.xml بلا مكتبة
  function docx(f) {
    return f.arrayBuffer().then(function (b) {
      var v = new DataView(b), e = b.byteLength - 22, dec = new TextDecoder();
      while (e >= 0 && v.getUint32(e, true) !== 0x06054b50) e--;
      if (e < 0) throw {};
      for (var n = v.getUint16(e + 10, true), p = v.getUint32(e + 16, true); n--;) {
        var nl = v.getUint16(p + 28, true), name = dec.decode(new Uint8Array(b, p + 46, nl));
        if (name === 'word/document.xml') {
          var o = v.getUint32(p + 42, true), start = o + 30 + v.getUint16(o + 26, true) + v.getUint16(o + 28, true), data = new Uint8Array(b, start, v.getUint32(p + 20, true));
          return v.getUint16(p + 10, true) ? new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text() : dec.decode(data);
        }
        p += 46 + nl + v.getUint16(p + 30, true) + v.getUint16(p + 32, true);
      }
      throw {};
    }).then(function (x) {
      var d = new DOMParser().parseFromString(x, 'text/xml');
      return Array.prototype.map.call(d.getElementsByTagName('w:p'), function (p) {
        return Array.prototype.map.call(p.getElementsByTagName('*'), function (n) { return n.nodeName === 'w:t' ? n.textContent : n.nodeName === 'w:tab' ? ' ' : n.nodeName === 'w:br' ? '\n' : ''; }).join('');
      }).join('\n');
    });
  }

  // ---------- الدخول ----------
  function hash(t) { return crypto.subtle.digest('SHA-256', new TextEncoder().encode(t)).then(function (b) { return Array.prototype.map.call(new Uint8Array(b), function (x) { return ('0' + x.toString(16)).slice(-2); }).join(''); }); }
  function start() {
    C = window.ALCTX;
    C.auth.onAuthStateChanged(function (u) {
      user = u; pro = false; office = false;
      if (!u) {
        box.innerHTML = '<section class="ask-rev"><p>سجّل الدخول لاستعمال المساعد. الحساب مجاني، ونستعمله لضبط حد الاستخدام اليومي.</p><button type="button" class="btn">تسجيل الدخول / إنشاء حساب</button></section>';
        $('button').onclick = C.login; return;
      }
      if (!u.emailVerified) { box.innerHTML = '<section class="ask-rev"><p>أكّد بريدك من الرسالة التي وصلتك، ثم أعد تحميل الصفحة.</p></section>'; return; }
      hash((u.email || '').trim().toLowerCase()).then(function (h) {
        pro = (A.pro || []).indexOf(h) >= 0;
        // عضو مكتب مشترك: يسأل العامل، فهو الذي يتحقق من الترخيص والاشتراك
        if (pro || !A.offices) return;
        return u.getIdToken().then(function (t) { return fetch(A.endpoint + '/v1/me', { method: 'POST', headers: { Authorization: 'Bearer ' + t } }); })
          .then(function (r) { return r.ok ? r.json() : {}; }).then(function (m) { pro = !!m.pro; office = !!m.office; }).catch(function () {});
      }).then(function () {
        if (user !== u) return;
        if (!A.live && !pro) { box.innerHTML = '<section class="ask-rev"><p>المساعد قيد الإعداد ولم يُفتح للعموم بعد. يمكنك الآن <a href="/search">البحث في الأنظمة والأحكام</a>.</p></section>'; return; }
        form();
      });
    });
  }
  if (window.ALCTX) start(); else {
    document.addEventListener('al-ready', start, { once: true });
    setTimeout(function () { if (!C) box.innerHTML = '<p>تعذر تحميل خدمة الدخول الآن. أعد تحميل الصفحة.</p>'; }, 15000);
  }
})();
