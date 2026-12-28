/* صفحة المساعد الذكي (/assistant): محادثة بخانة واحدة — دليل الحقوق. الشرح: docs/ASSISTANT.md
   الترتيب ملزم: يُحجب ما يدل على الأشخاص داخل المتصفح (redact.js)، ثم يراجعه المستخدم ويقرّ، ثم يُرسل.
   جدول الأسماء المحجوبة يبقى في ذاكرة الصفحة ولا يُرسل ولا يُحفظ، ويُستعمل لإعادة الأسماء إلى الجواب بعد وصوله.
   المحادثات تُحفظ في هذا المتصفح وحده (IndexedDB) وأسماؤها محجوبة، ولا يصل إلينا منها شيء بعد الجواب. */
(function () {
  'use strict';
  var A = window.ALASK || {}, D = window.ALDRAFT, box = document.getElementById('al-ask'); if (!box) return;
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var $ = function (q, r) { return (r || box).querySelector(q); }, all = function (q, r) { return Array.prototype.slice.call((r || box).querySelectorAll(q)); };
  var C = null, user = null, me = { pro: false }, laws = null;
  var conv = null, list = [], projects = [], proj = '', priv = false, busy = null, input = { text: '', doc: '', file: '', law: '', detail: false, kind: 'auto' };
  var MASK = /\[[^\[\]\d]{2,14}\d+\]/g, NAMES = {}; // جداول الأسماء بحسب المحادثة، في الذاكرة وحدها

  var KINDS = [['auto', 'يفهم المطلوب من كلامك'], ['ask', 'جواب عن سؤال'], ['defence', 'مذكرة دفاع'], ['reply', 'رد على مذكرة الخصم'], ['claim', 'صحيفة دعوى'], ['appeal', 'لائحة اعتراضية'], ['notice', 'إنذار أو مطالبة'], ['opinion', 'رأي قانوني'], ['study', 'دراسة قضية'], ['draft', 'صياغة عقد'], ['contract', 'مراجعة عقد']];
  // d: طلب مستند، فلا يُعرض إلا لمن تُتاح له الصياغة
  var START = [
    { t: 'اسأل عن حكم', s: 'المواد النافذة وشروطها', v: 'ما مدة الإشعار عند إنهاء عقد عمل غير محدد المدة؟' },
    { t: 'اتجاه القضاء', s: 'ما حكمت به المحاكم في مسألتك', v: 'ما اتجاه الأحكام في مسؤولية المقاول عن التأخر في التسليم؟' },
    { t: 'الالتزام والامتثال', s: 'ما يوجبه النظام على منشأة', v: 'ما التزامات المنشأة عند تسرب بيانات شخصية لعملائها؟' },
    { d: 1, t: 'مذكرة دفاع', s: 'الوقائع وأوجه الدفاع والطلبات', v: 'أعدّ مذكرة دفاع عن المدعى عليه في دعوى …\nالوقائع: …\nما لدينا من مستندات: …\nما نطلبه: …' },
    { d: 1, t: 'لائحة اعتراضية', s: 'أسباب الاعتراض وأثر كل سبب', v: 'اكتب لائحة اعتراضية على حكم …\nمنطوق الحكم: …\nأسبابه: …\nتاريخ تسلمه: …\nوجه اعتراضنا: …' },
    { d: 1, t: 'صياغة عقد', s: 'بما يحمي الطرف الذي تمثله', v: 'صُغ عقد … لمصلحة …\nالمقابل: …\nالمدة: …\nأهم الالتزامات: …' }
  ];
  // أسئلة جاهزة بحسب المجال: من مجموعة القياس المعتمدة (assistant/eval/questions.json)، فجوابها مجرّب. d كما في START
  var LIB = [
    { t: 'العمل', q: ['ما التعويض عن إنهاء عقد العمل غير محدد المدة لسبب غير مشروع؟', 'كم مكافأة نهاية الخدمة للعامل المستقيل بعد سبع سنوات؟', 'كيف يُحسب أجر ساعات العمل الإضافية؟', 'ما مدة فترة التجربة للعامل وهل يجوز تمديدها؟', 'كم مدة الإجازة السنوية للعامل؟'] },
    { t: 'العقود والإيجار', q: ['متى يجوز فسخ العقد لإخلال الطرف الآخر؟', 'هل للمحكمة تخفيض الشرط الجزائي في العقد؟', 'هل يحق للمؤجر إخلاء المستأجر قبل انتهاء العقد؟', 'ما أثر الظروف الاستثنائية الطارئة على تنفيذ العقد؟', 'هل يجوز إثبات العقد الذي تزيد قيمته على مئة ألف ريال بشهادة الشهود؟'] },
    { t: 'التجارة والشركات', q: ['ما مسؤولية مدير الشركة ذات المسؤولية المحدودة تجاه الشركة؟', 'خلال كم سنة تُسمع الدعوى التجارية؟', 'ما جزاء إصدار شيك بلا رصيد؟', 'ما أثر الإفلاس على الدعاوى القائمة ضد المدين؟', 'ما حقوق المستهلك في العدول عن الشراء الإلكتروني؟'] },
    { t: 'التقاضي والتحكيم', q: ['ما ميعاد الاعتراض بالاستئناف على حكم المحكمة التجارية؟', 'ما شروط قبول الدعوى في نظام المرافعات الشرعية؟', 'ما شروط صحة اتفاق التحكيم؟', 'متى يجوز طلب بطلان حكم التحكيم وما ميعاده؟', 'هل للمتهم الاستعانة بمحام أثناء التحقيق؟'] },
    { t: 'الأسرة', q: ['متى تنتهي حضانة الأم في نظام الأحوال الشخصية؟', 'هل يصح الخلع بلا حكم قضائي؟'] },
    { t: 'البيانات والجرائم والضرائب', q: ['ما حقوق صاحب البيانات الشخصية في طلب إتلافها؟', 'ما الغرامة على مخالفة نظام حماية البيانات الشخصية؟', 'ما عقوبة الابتزاز الإلكتروني؟', 'كم نسبة ضريبة التصرفات العقارية؟'] },
    { d: 1, t: 'المستندات', q: ['ادرس هذه القضية قبل رفعها، وبيّن مواطن القوة والضعف وما ينقص من البينات.\nموكلي: …\nالخصم: …\nالوقائع: …\nما لدينا من مستندات: …\nما يقوله الخصم: …', 'اكتب مذكرة رد على مذكرة الخصم.\nالدعوى: …\nما أثاره الخصم: …\nما نرد به من وقائع ومستندات: …', 'اكتب صحيفة دعوى أمام …\nالمدعي: …\nالوقائع بتواريخها: …\nالمستندات: …\nالطلبات: …', 'اكتب إنذارًا إلى … بسداد …\nأساس المطالبة: …\nالمهلة: …', 'اكتب رأيًا قانونيًا في …\nالوقائع: …\nالمستندات: …\nالسؤال: …'] }
  ], field = 0;
  var STAGE = { understand: 'يقرأ طلبك ويحدد المطلوب…', search: 'يبحث في الأنظمة والأحكام والقرارات…', write: 'يكتب من النصوص التي وجدها…', verify: 'يطابق كل استشهاد بنصه الأصلي…' };
  // رفع الوثائق للعموم يتبع upload في content/assistant.json، والعامل يفرضه أيضًا
  var docs = function () { return me.pro || A.upload; }, writes = function () { return me.pro || me.sub; };
  var most = function () { return me.pro ? 120000 : A.text || 60000; };
  var id = function () { return Date.now().toString(36) + Math.random().toString(36).slice(2, 8); };
  var names = function (c) { return NAMES[c.id] = NAMES[c.id] || {}; };
  var back = function (s) { return conv ? Redact.restore(s, names(conv)) : s; };

  // ---------- المحفوظات في هذا المتصفح ----------
  function store(mode, fn) {
    return new Promise(function (ok, no) {
      if (!A.keep) return mode === 'readonly' ? ok([]) : ok(); // keep: الحفظ في المتصفح مغلق حتى يشمله تقويم الأثر
      if (!window.indexedDB) return no();
      var r = indexedDB.open('al-ask', 1);
      r.onupgradeneeded = function () { r.result.createObjectStore('conv', { keyPath: 'id' }); };
      r.onerror = no;
      r.onsuccess = function () { var db = r.result, tx = db.transaction('conv', mode), q = fn(tx.objectStore('conv')); tx.oncomplete = function () { db.close(); ok(q && q.result); }; tx.onerror = tx.onabort = function () { db.close(); no(); }; };
    });
  }
  function load() {
    return store('readonly', function (s) { return s.getAll(); }).then(function (x) {
      x = (x || []).filter(function (c) { return c.u === user.uid; });
      list = x.filter(function (c) { return !c.p; }).sort(function (a, b) { return b.at - a.at; });
      projects = x.filter(function (c) { return c.p; }).sort(function (a, b) { return a.name < b.name ? -1 : 1; });
    }, function () { list = []; projects = []; });
  }
  function save(c) {
    if (c.priv) return;
    c.at = Date.now();
    if (list.indexOf(c) < 0) list.push(c);
    list.sort(function (a, b) { return b.at - a.at; });
    store('readwrite', function (s) { return s.put(c); }).catch(function () { say('تعذر الحفظ في هذا المتصفح. الجواب ظاهر أمامك، فانسخه قبل إغلاق الصفحة.'); });
    side();
  }
  function drop(ids) { return store('readwrite', function (s) { ids.forEach(function (i) { s.delete(i); }); }).catch(function () {}); }

  // ---------- هيكل الصفحة ----------
  function shell() {
    box.innerHTML = '<div class="al-chat"><aside class="al-side" id="al-side" aria-label="المحادثات"></aside><section class="al-main"><div class="al-top"><button type="button" class="al-ic al-burger" aria-expanded="false" aria-controls="al-side">المحادثات</button><span class="al-tag">ذكاء اصطناعي</span><span class="al-name"></span><label class="al-priv"><input type="checkbox"> محادثة سرية</label></div><div class="al-msgs" aria-live="polite"></div><div class="al-dock"></div></section></div>';
    $('.al-burger').onclick = function () { var on = $('.al-side').classList.toggle('open'); this.setAttribute('aria-expanded', on); };
    $('.al-priv input').onchange = function () {
      if (this.checked && conv && !conv.priv && conv.msgs.length) { fresh(true); return; }
      priv = this.checked; if (conv) conv.priv = priv; top();
    };
    side(); view();
  }
  function fresh(p) { if (busy) busy.abort(); conv = null; priv = !!p; input = { text: '', doc: '', file: '', law: '', detail: input.detail, kind: 'auto' }; $('.al-side').classList.remove('open'); side(); view(); var t = $('.al-in'); if (t) t.focus({ preventScroll: true }); }
  function open(c) { if (busy) busy.abort(); conv = c; priv = false; input.text = input.doc = input.law = input.file = ''; input.kind = 'auto'; $('.al-side').classList.remove('open'); side(); view(); window.scrollTo(0, document.body.scrollHeight); }
  function side(q) {
    var el = $('.al-side'); if (!el) return;
    if (!user) { el.innerHTML = '<button type="button" class="btn sm" data-a="login">تسجيل الدخول</button><p class="note">الحساب مجاني، ونستعمله لضبط حد الاستخدام اليومي.</p>'; $('[data-a=login]').onclick = C ? C.login : null; return; }
    var old = $('.al-find'), v = q === undefined ? (old ? old.value : '') : q, n = v.trim();
    el.innerHTML = '<button type="button" class="btn sm" data-a="new">محادثة جديدة</button>' +
      '<input class="al-find" type="search" placeholder="ابحث في محادثاتك" aria-label="ابحث في محادثاتك" value="' + esc(v) + '">' +
      (!A.keep ? '' : '<div class="al-proj"><button type="button" data-p="" aria-pressed="' + !proj + '">الكل</button>' + projects.map(function (p) { return '<button type="button" data-p="' + p.id + '" aria-pressed="' + (proj === p.id) + '">' + esc(p.name) + '</button>'; }).join('') + '<button type="button" data-a="proj">+ مشروع</button></div>') +
      '<ul class="al-list">' + (list.filter(function (c) { return (!proj || c.project === proj) && (!n || (c.title + ' ' + JSON.stringify(c.msgs)).indexOf(n) >= 0); }).slice(0, 200).map(function (c) {
        return '<li' + (c === conv ? ' class="on"' : '') + '><button type="button" data-c="' + c.id + '">' + esc(c.title) + '</button><button type="button" class="al-x" data-x="' + c.id + '" aria-label="حذف المحادثة: ' + esc(c.title) + '">×</button></li>'; }).join('') || '<li class="note">' + (n ? 'لا نتيجة.' : A.keep ? 'لا محادثات محفوظة.' : 'لا محادثات بعد.') + '</li>') + '</ul>' +
      (proj ? '<button type="button" class="al-l" data-a="rmproj">حذف هذا المشروع (تبقى محادثاته)</button>' : '') +
      (me.sub ? '<button type="button" class="al-l" data-a="mine">مستنداتي المعتمدة</button>' : '') +
      (me.used !== undefined ? '<p class="note">استُعمل ' + me.used + '% من حصتك' + (me.renews ? '، وتتجدد في ' + me.renews.split('-').reverse().map(Number).join('/') : ' هذا الشهر') + '.</p>' : '') +
      '<p class="note">' + (A.keep ? 'تُحفظ المحادثات في هذا المتصفح وحده، والأسماء فيها محجوبة.' : 'لا تُحفظ المحادثة، وتزول بإغلاق الصفحة. انسخ ما تحتاجه.') + '</p>' + (list.length ? '<button type="button" class="al-l" data-a="wipe">مسح كل المحادثات</button>' : '');
    var find = $('.al-find'); find.oninput = function () { side(this.value); var f = $('.al-find'); f.focus(); f.setSelectionRange(f.value.length, f.value.length); };
    $('[data-a=new]', el).onclick = function () { fresh(false); };
    all('[data-p]', el).forEach(function (b) { b.onclick = function () { proj = b.dataset.p; side(); }; });
    all('[data-c]', el).forEach(function (b) { b.onclick = function () { open(list.filter(function (c) { return c.id === b.dataset.c; })[0]); }; });
    all('[data-x]', el).forEach(function (b) { b.onclick = function () { sure(b, function () { var i = b.dataset.x; list = list.filter(function (c) { return c.id !== i; }); drop([i]); if (conv && conv.id === i) fresh(false); else side(); }); }; });
    if (A.keep) $('[data-a=proj]', el).onclick = function () { ask1(this, 'اسم المشروع', function (t) { var p = { id: 'p' + id(), p: 1, u: user.uid, name: t }; projects.push(p); store('readwrite', function (s) { return s.put(p); }).catch(function () {}); proj = p.id; side(); }); };
    if ($('[data-a=rmproj]', el)) $('[data-a=rmproj]', el).onclick = function () { sure(this, function () { var i = proj; proj = ''; projects = projects.filter(function (p) { return p.id !== i; }); drop([i]); list.forEach(function (c) { if (c.project === i) { c.project = ''; store('readwrite', function (s) { return s.put(c); }).catch(function () {}); } }); side(); top(); }); };
    if ($('[data-a=wipe]', el)) $('[data-a=wipe]', el).onclick = function () { sure(this, function () { drop(list.map(function (c) { return c.id; })); list = []; fresh(false); }); };
    if ($('[data-a=mine]', el)) $('[data-a=mine]', el).onclick = mine;
  }
  // تأكيد في الزر نفسه، بلا نافذة منبثقة
  function sure(b, fn) { if (b.dataset.sure) return fn(); var t = b.innerHTML; b.dataset.sure = 1; b.textContent = 'اضغط ثانية للتأكيد'; setTimeout(function () { delete b.dataset.sure; b.innerHTML = t; }, 4000); }
  function ask1(b, ph, fn) {
    var f = document.createElement('form'); f.className = 'al-one'; f.innerHTML = '<input maxlength="60" placeholder="' + ph + '" aria-label="' + ph + '"><button class="btn sm">حفظ</button>';
    b.replaceWith(f); f.firstChild.focus(); f.onsubmit = function (e) { e.preventDefault(); var t = f.firstChild.value.trim(); if (t) fn(t); };
  }
  function top() {
    var el = $('.al-name'); if (!el) return;
    $('.al-priv input').checked = priv; $('.al-priv').hidden = !user || !A.keep;
    $('.al-main').classList.toggle('priv', priv);
    el.innerHTML = conv && !conv.priv && conv.msgs.length ? '<select aria-label="المشروع"><option value="">بلا مشروع</option>' + projects.map(function (p) { return '<option value="' + p.id + '"' + (conv.project === p.id ? ' selected' : '') + '>' + esc(p.name) + '</option>'; }).join('') + '</select>' : '';
    var s = $('select', el); if (s) { s.hidden = !projects.length; s.onchange = function () { conv.project = s.value; save(conv); }; }
  }
  function view() {
    var m = $('.al-msgs'); top();
    if (!conv || !conv.msgs.length) {
      m.innerHTML = '<div class="al-hi"><h2>اكتب سؤالك' + (writes() ? '، أو اطلب مستندك' : '') + '</h2>' + (A.members && user && me.member === false ? '<p class="note">المساعد للمشتركين. <a href="' + (A.plans || '/subscription') + '">تعرّف إلى الاشتراك</a>، والبحث في الأنظمة والأحكام متاح للجميع.</p>' : '') + '<p>يفهم كلامك كما تكتبه، ويبحث في أنظمة الموقع وأحكامه وقراراته، ويجيب بالمواد وروابطها.' + (priv ? ' <b>هذه المحادثة سرية: لا تُحفظ حتى في متصفحك.</b>' : '') + '</p><div class="al-start">' +
        START.filter(function (s) { return !s.d || writes(); }).map(function (s) { return '<button type="button" data-v="' + esc(s.v) + '"><b>' + s.t + '</b><small>' + s.s + '</small></button>'; }).join('') + '</div><details class="al-lib"><summary>أسئلة جاهزة بحسب المجال</summary><div></div></details></div>';
      var fill = function (v) { input.text = v; dock(); var t = $('.al-in'), i = t.value.indexOf('…'); t.focus(); if (i >= 0) t.setSelectionRange(i, i + 1); };
      all('.al-start button').forEach(function (b) { b.onclick = function () { fill(b.dataset.v); }; });
      var L = LIB.filter(function (g) { return !g.d || writes(); }), lib = $('.al-lib div'), shelf = function () {
        lib.innerHTML = '<p class="al-fields">' + L.map(function (g, i) { return '<button type="button" data-g="' + i + '" aria-pressed="' + (i === field) + '">' + g.t + '</button>'; }).join('') + '</p><ul>' + (L[field] || L[field = 0]).q.map(function (q, i) { return '<li><button type="button" data-i="' + i + '">' + esc(q.split('\n')[0]) + '</button></li>'; }).join('') + '</ul>';
        all('[data-g]', lib).forEach(function (b) { b.onclick = function () { field = +b.dataset.g; shelf(); $('[data-g="' + field + '"]', lib).focus(); }; });
        all('[data-i]', lib).forEach(function (b) { b.onclick = function () { fill(L[field].q[+b.dataset.i]); }; });
      };
      shelf();
    } else {
      m.innerHTML = ''; conv.msgs.forEach(function (x, i) { m.appendChild(bubble(x, i)); });
      if (JSON.stringify(conv.msgs).match(MASK) && !Object.keys(names(conv)).length) m.insertAdjacentHTML('afterbegin', '<p class="note">الأسماء محجوبة في هذه المحادثة المحفوظة، لأننا لا نحفظ جدولها.</p>');
    }
    dock();
  }

  // ---------- خانة الكتابة ----------
  function dock() {
    var d = $('.al-dock'), draft = lastDraft();
    d.innerHTML = '<form class="al-box" novalidate><textarea class="al-in" rows="' + (conv && conv.msgs.length ? 1 : 2) + '" maxlength="30000" aria-label="اكتب سؤالك أو طلبك" placeholder="' + (conv && conv.msgs.length ? (draft ? 'اطلب تعديلًا على المسودة، أو اسأل عن شيء فيها' : 'تابع السؤال') : writes() ? 'اسأل، أو اطلب: أعدّ مذكرة دفاع في…' : 'اكتب سؤالك كما تقوله') + '">' + esc(input.text) + '</textarea><div class="al-att"></div>' +
      '<div class="al-row">' + (docs() ? '<label class="al-ic">إرفاق ملف<input type="file" class="vh" accept=".pdf,.docx,.txt"></label>' : '') + '<button type="button" class="al-ic" data-a="law">نظام من المكتبة</button>' +
      (SR ? '<button type="button" class="al-ic" data-a="mic" aria-pressed="false">إملاء</button>' : '') +
      (writes() ? '<select class="al-kind" aria-label="المطلوب">' + KINDS.filter(function (k) { return docs() || k[0] !== 'contract' && k[0] !== 'reply'; }).map(function (k) { return '<option value="' + k[0] + '"' + (k[0] === input.kind ? ' selected' : '') + '>' + k[1] + '</option>'; }).join('') + '</select>' : '') +
      '<label class="al-ic al-det"><input type="checkbox"' + (input.detail ? ' checked' : '') + '> ' + (A.deep || me.pro ? 'بحث تفصيلي' : 'جواب مفصل') + '</label><button type="submit" class="btn sm">إرسال</button></div><p class="ask-msg" role="alert"></p></form>' +
      '<p class="al-foot">يجيب ذكاء اصطناعي وقد يخطئ. راجع النص الأصلي بالروابط، ولا تكتب اسمًا ولا رقم هوية ولا بيانات صحية أو جنائية تخص شخصًا.</p>';
    $('.al-main').classList.toggle('talk', !!(conv && conv.msgs.length));
    var t = $('.al-in'); grow(t);
    t.oninput = function () { input.text = t.value; grow(t); };
    t.onkeydown = function (e) { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing && window.matchMedia('(pointer:fine)').matches) { e.preventDefault(); submit(); } };
    $('.al-box').onsubmit = function (e) { e.preventDefault(); submit(); };
    $('.al-det input').onchange = function () { input.detail = this.checked; };
    if ($('.al-kind')) $('.al-kind').onchange = function () { input.kind = this.value; };
    if ($('input[type=file]')) $('input[type=file]').onchange = function () { readFile(this); };
    $('[data-a=law]').onclick = function () { pickLaw(); };
    if ($('[data-a=mic]')) $('[data-a=mic]').onclick = function () { mic(this); };
    attached();
  }
  function grow(t) { t.style.height = 'auto'; t.style.height = Math.min(t.scrollHeight + 2, 320) + 'px'; }
  function say(t) { var m = $('.al-dock .ask-msg'); if (m) m.textContent = t || ''; }
  function attached(note) {
    var a = $('.al-att'); if (!a) return;
    a.innerHTML = (input.doc ? '<span class="al-chip">' + esc(input.file) + ' <button type="button" data-r="doc" aria-label="إزالة الملف">×</button></span>' : '') + (input.law ? '<span class="al-chip">' + esc(input.law) + ' <button type="button" data-r="law" aria-label="إزالة النظام">×</button></span>' : '') + (note ? '<small role="status">' + esc(note) + '</small>' : '');
    all('[data-r]', a).forEach(function (b) { b.onclick = function () { input[b.dataset.r] = ''; attached(); }; });
  }
  function lawList() {
    return laws ? Promise.resolve(laws) : fetch('/ls/meta.json').then(function (r) { return r.json(); }).then(function (m) { laws = {}; m.laws.forEach(function (L) { laws[L[1]] = L[0]; }); return laws; });
  }
  function pickLaw() {
    var a = $('.al-att'); if ($('#al-law')) return $('#al-law').focus();
    a.insertAdjacentHTML('beforeend', '<span class="al-law"><input id="al-law" list="al-laws" autocomplete="off" aria-label="النظام" placeholder="اكتب جزءًا من اسم النظام"><datalist id="al-laws"></datalist></span>');
    var i = $('#al-law'); i.focus();
    lawList().then(function (m) { var d = $('#al-laws'); if (d) d.innerHTML = Object.keys(m).map(function (t) { return '<option value="' + esc(t) + '">'; }).join(''); }, function () { say('تعذر تحميل قائمة الأنظمة.'); });
    i.oninput = i.onchange = function () { if (laws && laws[i.value]) { input.law = i.value; attached(docs() && !input.doc ? 'أرفق مشروعًا لمقارنته بهذا النظام، أو أرسل كما هو لتلخيصه.' : ''); $('.al-in').focus(); } };
    i.onkeydown = function (e) { if (e.key === 'Enter') e.preventDefault(); };
  }

  // الإملاء بخدمة المتصفح نفسه، وتُستأذن أول مرة لأن الصوت يُعالج عند مزود المتصفح
  var SR = A.mic && (window.SpeechRecognition || window.webkitSpeechRecognition), rec = null;
  function mic(b) {
    if (rec) return rec.stop();
    var ok = false; try { ok = localStorage.getItem('al_ask_mic') === '1'; } catch (e) {}
    if (!ok) {
      $('.al-att').innerHTML = '<span class="al-note">يحوّل متصفحك صوتك إلى نص، وقد يرسل الصوت إلى خدمة مزوده خارج المملكة. لا يصل الصوت إلينا. ولا تذكر فيه اسمًا ولا بيانًا يدل على شخص. <button type="button" class="btn sm">موافق، ابدأ</button></span>';
      $('.al-note button').onclick = function () { try { localStorage.setItem('al_ask_mic', '1'); } catch (e) {} attached(); mic($('[data-a=mic]')); };
      return;
    }
    var t = $('.al-in'), base = t.value ? t.value.replace(/\s*$/, ' ') : '';
    rec = new SR(); rec.lang = 'ar-SA'; rec.continuous = true; rec.interimResults = true;
    rec.onresult = function (e) { var s = ''; for (var i = 0; i < e.results.length; i++) s += e.results[i][0].transcript; t.value = input.text = base + s; grow(t); };
    rec.onerror = function (e) { say(e.error === 'not-allowed' ? 'لم يأذن المتصفح باستعمال الميكروفون.' : e.error === 'no-speech' ? '' : 'تعذر الإملاء الآن.'); };
    rec.onend = function () { rec = null; b.setAttribute('aria-pressed', 'false'); b.textContent = 'إملاء'; };
    rec.start(); b.setAttribute('aria-pressed', 'true'); b.textContent = 'إيقاف الإملاء'; say('');
  }

  // ---------- مراجعة ما سيُرسل ----------
  var ready = null;
  function words() {
    return ready = ready || fetch('/static/redact-vocab.txt?v=' + (A.v || '')).then(function (r) { if (!r.ok) throw 0; return r.text(); }).then(Redact.vocab).catch(function (e) { ready = null; throw e; });
  }
  function lastDraft() { if (!conv) return null; for (var i = conv.msgs.length - 1, n = 0; i >= 0 && n < 3; i--) { var m = conv.msgs[i]; if (m.o) { n++; if (D.is(m.o)) return m; } } return null; }
  function submit() {
    if (busy) return;
    if (rec) rec.stop();
    input.text = $('.al-in').value.trim();
    if (!user) { say('سجّل الدخول لإرسال طلبك. ما كتبته باقٍ.'); return C && C.login(); }
    if (!user.emailVerified) return say('أكّد بريدك من الرسالة التي وصلتك، ثم أعد تحميل الصفحة.');
    var follow = conv && conv.msgs.length;
    if (input.text.length < (follow ? 2 : 6) && !input.doc && !input.law) return say('اكتب السؤال كاملًا.');
    if (/…/.test(input.text)) return say('أكمل مواضع النقاط (…) أو احذفها.');
    // المفردات شرط: بلا تحميلها يفوت الحجبَ أكثر الأسماء، فلا نعرض المراجعة
    words().then(function () { review([], {}); }, function () { say('تعذر تحميل أداة حجب الأسماء. تحقق من الاتصال ثم أعد المحاولة.'); });
  }
  /** بدائل هذه الرسالة على ترقيم المحادثة: للاسم الواحد بديل واحد فيها كلها، ولا يتكرر بديل لاسمين. */
  function unify(r) {
    var N = conv ? names(conv) : {}, max = {}, to = {}, map = {}, kind = function (k) { return k.slice(1).replace(/\s*\d+\]$/, ''); }, num = function (k) { return +/(\d+)\]$/.exec(k)[1]; };
    Object.keys(N).concat(conv ? JSON.stringify(conv.msgs).match(MASK) || [] : []).forEach(function (k) { max[kind(k)] = Math.max(max[kind(k)] || 0, num(k)); });
    Object.keys(r.map).forEach(function (k) {
      var same = Object.keys(N).filter(function (n) { return N[n] === r.map[k] && kind(n) === kind(k); })[0];
      to[k] = same || '[' + kind(k) + ' ' + (max[kind(k)] = (max[kind(k)] || 0) + 1) + ']'; map[to[k]] = r.map[k];
    });
    return { text: r.text.replace(MASK, function (k) { return to[k] || k; }), map: map };
  }
  function review(manual, keep) {
    var SEP = '\n\u2063\n', dr = lastDraft(), keys = [];
    if (input.text) keys.push(['question', 'طلبك', input.text]);
    if (input.doc) keys.push(['text', 'الملف: ' + input.file, input.doc]);
    // المسودة التي عدّلها صاحبها بيده تُراجع معه من جديد، والتي لم تُعدّل خرجت من العامل محجوبة
    if (dr && dr.edit) keys.push(['prev', 'المسودة بعد تعديلك', D.core(D.each(dr.edit, back))]);
    // تُحجب الأجزاء كلها معًا حتى يأخذ الاسم الواحد البديل نفسه فيها
    var r = unify(Redact.run(keys.map(function (k) { return k[2]; }).join(SEP), { manual: manual }));
    var text = r.text.replace(MASK, function (k) { return keep[r.map[k]] ? r.map[k] : k; }), parts = text.split(SEP), n = (text.match(MASK) || []).length, doc = keys.length > 1 || text.length > 1200;
    var d = $('.al-dock');
    d.innerHTML = '<section class="ask-rev"><h2>راجع ما سيُرسل</h2><p>' + (n ? 'حجبنا في متصفحك ما بدا أنه اسم أو بيان يدل على شخص. <b>وقد يفوت الحجب اسمًا</b>، فاقرأ النص، وحدّد ما بقي ثم اضغط "احجب المحدد". واضغط على أي بديل لإظهاره إن حُجب خطأً.' : 'لم نجد في النص ما يدل على شخص. <b>وقد يفوت الحجب اسمًا</b>، فإن بقي فيه اسم أو بيان فحدّده ثم اضغط "احجب المحدد".') + '</p>' +
      keys.map(function (k, i) { return (keys.length > 1 ? '<h3>' + esc(k[1]) + '</h3>' : '') + '<div class="ask-tx" tabindex="0">' + mark(parts[i] || '', r.map) + '</div>'; }).join('') + (input.law ? '<p><b>النظام:</b> ' + esc(input.law) + '</p>' : '') +
      '<p class="note">يُرسل النص الظاهر أعلاه' + (conv && conv.msgs.length ? ' وما سبقه في هذه المحادثة' : '') + ' إلى نموذج الذكاء الاصطناعي Claude من شركة Anthropic خارج المملكة لإعداد الجواب. لا نحفظ سؤالك ولا الجواب، ولا تُرسل الأسماء المحجوبة ولا بريدك.' + (me.review ? ' وإن كان طلبك مستندًا حُفظت نسخته المحجوبة ليراجعها محامٍ في المكتب.' : '') + (A.live ? ' التفاصيل في <a href="/privacy" target="_blank" rel="noopener">سياسة الخصوصية</a>.' : '') + '</p>' +
      (doc ? '<label class="chk"><input type="checkbox" id="ask-ok"> راجعت النص كله، وليس فيه ما يدل على شخص بعينه ولا بيانات صحية أو جنائية تخصه.</label>' : '') +
      '<p class="ask-msg" role="alert"></p><div class="ask-acts"><button type="button" class="btn sm" data-a="send">' + (doc ? 'إرسال' : 'راجعته ولا يدل على شخص، أرسل') + '</button><button type="button" class="btn ghost sm" data-a="hide">احجب المحدد</button><button type="button" class="btn ghost sm" data-a="edit">تعديل</button></div></section>';
    $('[data-a=edit]').onclick = function () { dock(); $('.al-in').focus(); };
    $('[data-a=hide]').onclick = function () {
      var s = String(window.getSelection()).trim();
      if (s.length < 2 || /[\[\]]/.test(s)) return say('حدّد الكلمة بالمؤشر أو باللمس أولًا.');
      delete keep[s]; review(manual.concat([s]), keep);
    };
    all('.ask-tx button').forEach(function (b) { b.onclick = function () { var val = r.map[b.textContent]; keep[val] = 1; review(manual.filter(function (m) { return m !== val; }), keep); }; });
    $('[data-a=send]').onclick = function () {
      if (doc && !$('#ask-ok').checked) return say('أكّد أنك راجعت النص.');
      var left = Redact.leaks(text);
      if (left.length) return say('بقي في النص بيان لا يجوز إرساله: ' + left.join('، ') + '.');
      go(keys, parts, r.map, dr);
    };
    $('[data-a=send]').focus({ preventScroll: true }); d.scrollIntoView({ block: 'end' });
  }
  function mark(t, map) {
    return esc(t).replace(MASK, function (k) { return map[k] ? (/^\[(?:هوية|جوال|حساب|بريد|جواز|رقم|عنوان|لوحة)/.test(k) ? '<mark>' + k + '</mark>' : '<button type="button" title="إظهار">' + k + '</button>') : k; });
  }

  // ---------- الإرسال ----------
  function brief(o) { return ((o.message || '') + '\n' + (o.title || '') + '\n' + (o.sections || []).map(function (s) { return (s.heading || '') + '\n' + s.paragraphs.map(function (p) { return p.text; }).join('\n'); }).join('\n')).trim(); }
  // أرقام الأحكام المنشورة في جواب سابق تشبه أرقام الهويات، فلا تُعاد إلى الخادم. وتُرسل مصادر الجواب بروابطها فيجلبها بنفسه
  function pub(t) { return t.replace(/\d{9,}/g, '[رقم الحكم]'); }
  function go(keys, parts, map, dr) {
    if (!conv) conv = { id: id(), u: user.uid, title: '', project: proj, at: Date.now(), priv: priv, msgs: [] };
    var N = names(conv), body = { task: input.law ? (input.doc ? 'compare' : 'summary') : input.kind }, hist = [], k;
    for (k in map) N[k] = map[k];
    for (var i = 0; i < conv.msgs.length; i++) if (conv.msgs[i].o && conv.msgs[i - 1] && conv.msgs[i - 1].q) hist.push({ q: conv.msgs[i - 1].q.slice(0, 6000), a: pub(brief(conv.msgs[i].o)).slice(0, conv.msgs[i].o.draft ? 800 : 4000) });
    keys.forEach(function (x, j) { body[x[0]] = parts[j]; });
    // ما لا يُكتب معه طلب: الملف وحده يُحلل، ولا يُسأل عنه
    if (!body.question && !input.law) { if (body.task === 'auto' || body.task === 'ask') body.task = 'summary'; }
    if (input.detail) body.detail = true;
    if (input.law) body.ref = { law: laws[input.law] };
    else if (hist.length) { body.history = hist.slice(-4); if (dr && !body.prev) body.prev = pub(D.core(D.build(dr.o))).slice(0, 60000);
      var seen = {}; body.refs = (dr ? [dr] : []).concat(conv.msgs.filter(function (m) { return m.o; }).slice(-1)).reduce(function (a, m) { return a.concat(m.o.sources || []); }, []).filter(function (s) { return s.url && !seen[s.url] && (seen[s.url] = 1); }).slice(0, 40).map(function (s) { return { u: s.url, i: s.i }; }); }
    if (body.task === 'summary' || body.task === 'compare') delete body.prev;
    conv.msgs.push({ q: body.question || (input.law ? (input.doc ? 'قارن الملف بـ' : 'لخّص ') + input.law : 'حلّل الملف المرفق'), f: input.doc ? input.file : '', l: input.law });
    if (!conv.title) conv.title = conv.msgs[0].q.replace(/\s+/g, ' ').slice(0, 70);
    var sent = { text: input.text, doc: input.doc, file: input.file, law: input.law, detail: input.detail, kind: input.kind };
    input.text = input.doc = input.law = input.file = ''; input.kind = 'auto';
    view(); ask(body, sent, dr);
  }
  function ask(body, sent, dr) {
    var c = conv, m = $('.al-msgs'), w = document.createElement('div'), ctl = busy = window.AbortController ? new AbortController() : { abort: function () {} };
    w.className = 'al-a ask-wait'; w.innerHTML = '<span class="ask-spin" aria-hidden="true"></span><p>' + (STAGE[body.task === 'auto' ? 'understand' : 'search']) + '</p><button type="button" class="al-l">إلغاء</button>'; m.appendChild(w); w.scrollIntoView({ block: 'end' });
    $('button', w).onclick = function () { ctl.abort(); };
    $('.al-box button[type=submit]').disabled = true;
    // جواب السؤال يُعرض فقرة فقرة: كل ما يصل اجتاز المطابقة، والنتيجة الكاملة تحل محله في موضعه
    var part = { sources: [], sections: [] }, lv = null, paint = function (x) {
      if (x.start) { part.sections = []; part.sources = []; if (lv) lv.innerHTML = ''; return; }
      var s = part.sections[x.section] = part.sections[x.section] || { heading: x.heading, kind: x.kind, paragraphs: [] };
      s.paragraphs.push(x.paragraph); part.sources = x.sources;
      if (!lv) { lv = document.createElement('div'); lv.className = 'al-a ask-out live'; lv.addEventListener('click', function (e) { var b = e.target.closest('.ask-c'); if (b) quote(b, part); }); m.insertBefore(lv, w); lv.scrollIntoView({ block: 'start' }); }
      var open = $('.ask-q', lv); if (open) open = { t: open.closest('.ask-p').querySelector('p').textContent, k: open.dataset.k };
      lv.innerHTML = WARN + sections(part.sections.filter(Boolean));
      if (open) all('.ask-c', lv).some(function (b) { if (b.dataset.n + b.dataset.q === open.k && b.closest('p').textContent === open.t) { quote(b, part); return true; } });
    };
    var show = function (f) {
      var n = f.filter(function (s) { return s.kind === 'article'; }).length, j = f.filter(function (s) { return s.kind === 'judgment'; }).length, d = document.createElement('details'), old = $('.ask-found', w); if (old) old.remove();
      d.className = 'ask-found'; d.innerHTML = '<summary>وُجد في المكتبة: مواد (' + n + ')، أحكام (' + j + ')' + (f.length > n + j ? '، غيرها (' + (f.length - n - j) + ')' : '') + '</summary><ul>' + f.map(function (s) { return '<li>' + (s.url ? '<a href="' + esc(s.url) + '" target="_blank" rel="noopener">' + esc(s.title) + '</a>' : esc(s.title)) + '</li>'; }).join('') + '</ul>';
      w.appendChild(d);
    };
    var p = $('p', w), over = function () { if (busy === ctl) busy = null; if ($('.al-box button[type=submit]')) $('.al-box button[type=submit]').disabled = false; };
    user.getIdToken().then(function (tok) {
      return fetch(A.endpoint + '/v1/run', { method: 'POST', signal: ctl.signal, headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + tok }, body: JSON.stringify(body) });
    }).then(function (r) {
      if (!r.ok) return r.json().then(function (x) { throw { msg: x.error }; }, function () { throw {}; });
      var rd = r.body.getReader(), dec = new TextDecoder(), buf = '', out = null;
      return (function pump() {
        return rd.read().then(function (x) {
          buf += dec.decode(x.value || new Uint8Array(), { stream: !x.done });
          var L = buf.split('\n'); buf = L.pop();
          L.forEach(function (l) { if (!l) return; var o = JSON.parse(l); if (o.error) throw { msg: o.error }; if (o.part) paint(o.part); if (o.found && !lv) show(o.found); if (o.stage) p.textContent = (lv && o.stage === 'search' ? 'أبحث عما بقي من السؤال…' : STAGE[o.stage]) || ''; if (o.result) out = o.result; });
          if (!x.done) return pump();
          if (!out) throw {};
          return out;
        });
      })();
    }).then(function (o) {
      over();
      if (o.task === 'revise' && dr) o.was = dr.o.was || dr.o.task;
      var x = { o: o }; c.msgs.push(x); save(c);
      if (conv !== c) return;
      var b = bubble(x, c.msgs.length - 1), at = lv && lv.getBoundingClientRect().top; if (lv) lv.remove(); w.replaceWith(b); dock(); top();
      // من بدأ القراءة لا يُنقل عن موضعه
      if (lv) window.scrollBy(0, b.getBoundingClientRect().top - at); else b.scrollIntoView({ block: 'start' });
    }).catch(function (e) {
      over(); c.msgs.pop();
      if (conv !== c) return;
      if (!c.msgs.length) { delete NAMES[c.id]; conv = null; }
      input = sent; view(); say(e && e.name === 'AbortError' ? 'أُلغي الطلب.' : (e && e.msg) || 'تعذر إتمام الطلب الآن. تحقق من الاتصال ثم أعد المحاولة.');
    });
  }

  // ---------- الجواب ----------
  var TAG = { high: 'خطر مرتفع', medium: 'خطر متوسط', low: 'خطر منخفض', 'new': 'جديد', changed: 'تغيّر حكمه', removed: 'لم يرد في المشروع', same: 'باقٍ كما هو' };
  var KIND = { article: 'مادة نظامية', judgment: 'حكم قضائي', order: 'قرار أو تعميم', principle: 'مبدأ قضائي', codex: 'مدونة قرارات', contract: 'النص المرفوع', text: 'الوقائع', absent: 'نتيجة بحث' };
  var INFO = '<b>معلومة نظامية عامة أعدها الذكاء الاصطناعي.</b> ليست استشارة ولا رأيًا في حالتك، وقد يقع فيها خطأ، فراجع النص الأصلي بالروابط.', WARN = '<aside class="ask-warn"><p>' + INFO + '</p></aside>';
  function sections(list) {
    return list.map(function (s) {
      return '<div class="ask-sec' + (s.kind === 'contrary' ? ' contrary' : '') + '">' + (s.kind === 'contrary' ? '<h3>اتجاه مخالف' + (s.heading ? ': ' + esc(back(s.heading)) : '') + '</h3>' : s.heading ? '<h3>' + esc(back(s.heading)) + '</h3>' : '') +
        s.paragraphs.map(function (p) {
          return '<div class="ask-p">' + (p.tag ? '<span class="ask-tag t-' + p.tag + '">' + (TAG[p.tag] || '') + '</span>' : '') + '<p>' + esc(back(p.text)) + ' ' +
            p.cites.map(function (c) { return '<button type="button" class="ask-c" aria-expanded="false" aria-label="المصدر ' + c.n + '" data-q="' + esc(c.quote) + '" data-n="' + c.n + '">' + c.n + '</button>'; }).join('') + '</p>' +
            (p.strength && p.strength.label ? '<small class="ask-s s-' + p.strength.level + '">' + esc(p.strength.label) + '</small>' : '') + '</div>';
        }).join('') + '</div>';
    }).join('');
  }
  function bubble(x, i) {
    var el = document.createElement('div');
    if (!x.o) { el.className = 'al-q'; el.innerHTML = '<p>' + esc(back(x.q)) + '</p>' + (x.f ? '<small>' + esc(x.f) + '</small>' : ''); return el; }
    var o = x.o, doc = D.is(o), draft = o.draft, h = '';
    el.className = 'al-a ask-out' + (draft ? ' draft' : '');
    if (o.sections && o.sections.length) {
      // التنبيه أول الجواب لا آخره، ومعه الطريق إلى المحامي
      h += '<aside class="ask-warn"><p>' + (draft
        ? '<b>مسودة داخلية للمحامي.</b> أعدها الذكاء الاصطناعي، ولا تُودع ولا تُسلَّم إلى موكل قبل أن يراجعها محامٍ مرخص ويعتمدها.'
        : INFO) + '</p>' +
        (draft ? '' : '<a class="btn sm" href="/request?s=opinion">اطلب رأيًا مكتوبًا</a>') + '</aside>';
      if (o.personal && !draft) h += '<p class="ask-per">سؤالك عن حالة بعينها. المعروض هنا هو الحكم العام في النصوص، وتطبيقه على وقائعك يحتاج إلى محامٍ يطّلع عليها.</p>';
    }
    if (o.message) h += '<p class="ask-none">' + esc(o.message) + '</p>' + (o.status === 'needs_plan' ? '<p><a class="btn sm" href="/request">اطلب المستند من المكتب</a></p>' : o.status === 'no_support' || o.status === 'out_of_scope' ? '<p><a class="btn ghost sm" href="/request?s=opinion">اسأل محاميًا</a></p>' : '');
    if (doc) h += '<div class="al-doc" dir="rtl"></div>'; else { if (o.title) h += '<h2>' + esc(back(o.title)) + '</h2>'; h += sections(o.sections || []); }
    var con = doc ? o.sections.filter(function (s) { return s.kind === 'contrary'; }) : [];
    if (con.length) h += '<div class="al-alert"><p><b>تنبيه لك وحدك:</b> ما يلي قد يحتج به الخصم، وليس في المستند.</p>' + sections(con) + '</div>';
    if ((o.gaps || []).length) h += '<div class="ask-gaps"><h3>' + (draft ? 'ما ينقص المسودة أو يلزم الانتباه له' : 'ما لم نجد له سندًا') + '</h3><ul>' + o.gaps.map(function (g) { return '<li>' + esc(back(g)) + '</li>'; }).join('') + '</ul></div>';
    if (o.dropped) h += '<p class="ask-drop">حُذف من الجواب ما لم يجتز مطابقة النص الأصلي (' + (o.dropped === 1 ? 'فقرة واحدة' : o.dropped === 2 ? 'فقرتان' : o.dropped + (o.dropped < 11 ? ' فقرات' : ' فقرة')) + ').</p>';
    if ((o.tools || []).length) h += '<p class="ask-tools">' + o.tools.map(function (t) { return '<a class="btn ghost sm" href="' + esc(t.url) + '">' + esc(t.title) + '</a>'; }).join(' ') + '</p>';
    var src = (o.sources || []).filter(function (s) { return !doc || s.kind !== 'text'; });
    if (src.length) h += '<details class="ask-src"' + (draft ? '' : ' open') + '><summary>المصادر (' + src.length + ')</summary><ol>' + src.map(function (s) {
      return '<li value="' + s.n + '">' + (s.url ? '<a href="' + esc(s.url) + '" target="_blank" rel="noopener">' + esc(s.title) + '</a>' : esc(s.title)) + ' <small>' + KIND[s.kind] + (s.sub ? ' · ' + esc(s.sub) : '') + '</small>' +
        (s.status ? '<span class="ask-st">' + esc(s.status) + '</span>' : '') + (s.origin || s.checked ? '<small>' + (s.origin ? 'نقلًا عن ' + esc(s.origin) : '') + (s.checked ? (s.origin ? '، ' : '') + 'آخر تحديث للنسخة ' + esc(s.checked) : '') + '</small>' : '') + '</li>'; }).join('') + '</ol></details>';
    if ((o.next || []).length) h += '<div class="ask-next"><h3>تابع البحث</h3>' + o.next.map(function (q) { return '<button type="button" class="btn ghost sm" data-next="' + esc(back(q)) + '">' + esc(back(q)) + '</button>'; }).join('') + '</div>';
    if (o.sections && o.sections.length) h += '<div class="ask-acts">' + (doc ? '<button type="button" class="btn sm" data-a="word">تنزيل Word</button><button type="button" class="btn ghost sm" data-a="edit" aria-pressed="false">تعديل بيدي</button><button type="button" class="btn ghost sm" data-a="ai">اطلب تعديلًا</button><button type="button" class="btn ghost sm" data-a="print">طباعة أو PDF</button>' : '') + '<button type="button" class="btn ghost sm" data-a="copy">نسخ</button>' + (!doc && (A.english || me.pro) ? '<button type="button" class="btn ghost sm" data-a="en" lang="en">English</button>' : '') + (doc && me.office ? '<button type="button" class="btn ghost sm" data-a="office">احفظ في مسودات المكتب</button>' : '') + '</div>';
    el.innerHTML = h;
    var page = $('.al-doc', el), blocks = function () { return D.read(page); };
    if (page) page.innerHTML = D.html(D.each(x.edit || D.build(o), back));
    el.addEventListener('click', function (e) {
      var b = e.target.closest('.ask-c'), n = e.target.closest('[data-next]'), t = $('.al-in'); if (b) quote(b, o);
      if (n && t) { t.value = input.text = n.dataset.next; grow(t); t.focus(); } // يُعرض في الخانة ولا يُرسل حتى يراجعه صاحبه
    });
    var on = function (a, fn) { var b = $('[data-a=' + a + ']', el); if (b) b.onclick = function () { fn.call(b); }; }, title = function () { return back(o.title || o.kind || 'مسودة'); };
    on('copy', function () { var b = this; navigator.clipboard.writeText(doc ? D.plain(blocks()) + '\n\nالأسانيد:\n' + refs(src) : text(o)).then(function () { b.textContent = 'نُسخ'; }, function () { b.textContent = 'تعذر النسخ'; }); });
    on('word', function () { ALDOCX.save(title(), blocks()); });
    on('print', function () { if (!ALDOCX.print(title(), blocks())) say('اسمح للموقع بفتح نافذة الطباعة.'); });
    on('en', function () { english(this, el, x); });
    on('ai', function () { var t = $('.al-in'); if (t) { t.placeholder = 'مثال: قوِّ الدفع الثاني، واختصر الوقائع'; t.focus(); } });
    on('office', function () {
      var s = src.filter(function (s) { return s.url; }).map(function (s) { return { t: s.title, u: s.url }; });
      try { sessionStorage.setItem('al_office_draft', JSON.stringify({ title: title(), text: D.plain(blocks()), src: s })); location.href = '/office#drafts'; } catch (e) { this.textContent = 'تعذر الحفظ'; }
    });
    on('edit', function () {
      var ed = page.isContentEditable; page.contentEditable = ed ? 'false' : 'true'; this.setAttribute('aria-pressed', !ed); this.textContent = ed ? 'تعديل بيدي' : 'حفظ التعديل';
      if (!ed) return page.focus();
      // تُحفظ بأسمائها محجوبة كبقية المحادثة
      var N = names(conv), vals = Object.keys(N).sort(function (a, b) { return N[b].length - N[a].length; });
      x.edit = D.each(blocks(), function (t) { vals.forEach(function (k) { if (N[k].length > 1) t = t.split(N[k]).join(k); }); return t; }); save(conv); dock();
    });
    if (page) page.addEventListener('paste', function (e) { e.preventDefault(); document.execCommand('insertText', false, (e.clipboardData || window.clipboardData).getData('text/plain')); });
    return el;
  }
  function quote(b, o) {
    var p = b.closest('.ask-p') || b.closest('.al-a'), old = $('.ask-q', p), on = old && old.dataset.k === b.dataset.n + b.dataset.q;
    if (old) old.remove();
    all('.ask-c', p).forEach(function (x) { x.setAttribute('aria-expanded', 'false'); });
    if (on) return;
    var s = o.sources.filter(function (x) { return x.n === +b.dataset.n; })[0]; if (!s) return;
    b.setAttribute('aria-expanded', 'true');
    var h = '<blockquote class="ask-q" data-k="' + esc(b.dataset.n + b.dataset.q) + '">"' + esc(back(b.dataset.q)) + '"<cite>' + (s.url ? '<a href="' + esc(s.url) + '" target="_blank" rel="noopener">' + esc(s.title) + '</a>' : esc(s.title)) + '</cite>' + (s.status ? '<span class="ask-st">' + esc(s.status) + '</span>' : '') + '</blockquote>', d = b.closest('.al-doc');
    // في المستند يظهر الاقتباس أسفله ثابتًا، فلا يدخل في نصه
    if (d) d.insertAdjacentHTML('afterend', h.replace('ask-q', 'ask-q al-pin')); else p.insertAdjacentHTML('beforeend', h);
  }
  function refs(src) { return src.map(function (s) { return s.n + '. ' + s.title + (s.status ? ' (' + s.status + ')' : '') + (s.url ? ' ' + s.url : ''); }).join('\n'); }
  function text(o) {
    return [o.draft ? 'مسودة داخلية أعدها الذكاء الاصطناعي، ولا تُستعمل قبل مراجعة محامٍ مرخص واعتمادها.' : 'معلومة نظامية عامة أعدها الذكاء الاصطناعي، وليست استشارة. دليل الحقوق، arablawyers.xyz', o.title && back(o.title)]
      .concat(o.sections.map(function (s) { return (s.heading ? back(s.heading) + '\n' : '') + s.paragraphs.map(function (p) { return back(p.text) + ' ' + p.cites.map(function (c) { return '[' + c.n + ']'; }).join(''); }).join('\n'); }))
      .concat(o.gaps.length ? [(o.draft ? 'ما ينقص المسودة' : 'ما لم نجد له سندًا') + ':\n' + o.gaps.map(back).join('\n')] : []).concat(['المصادر:\n' + refs(o.sources)]).filter(Boolean).join('\n\n');
  }

  // ---------- الترجمة إلى الإنجليزية ----------
  // تُرسل فقرات الجواب كما خرجت من العامل، بأسمائها المحجوبة. وأرقام الأحكام الطويلة تشبه أرقام الهويات فتُستبدل ببدائل ثم تعود
  function english(b, el, x) {
    var old = $('.al-en', el), o = x.o, long = [], rows = [];
    if (old) { old.hidden = !old.hidden; b.setAttribute('aria-pressed', !old.hidden); return; }
    var put = function (t, k, c) { if (t && t.trim()) rows.push({ k: k, c: c || [], t: t.replace(/\d{9,}/g, function (n) { var i = long.indexOf(n); if (i < 0) i = long.push(n) - 1; return '[حكم ' + (i + 1) + ']'; }) }); };
    put(o.title, 'h3');
    o.sections.forEach(function (s) { put((s.kind === 'contrary' ? 'اتجاه مخالف' + (s.heading ? ': ' : '') : '') + (s.heading || ''), 'h4'); s.paragraphs.forEach(function (p) { put(p.text, 'p', p.cites.map(function (c) { return c.n; })); }); });
    (o.gaps || []).forEach(function (g, i) { if (!i) put(o.draft ? 'ما ينقص المسودة' : 'ما لم نجد له سندًا', 'h4'); put(g, 'p'); });
    b.disabled = true; b.textContent = 'Translating…';
    var done = function (t) { b.disabled = false; b.textContent = 'English'; if (t) say(t); };
    user.getIdToken().then(function (tok) {
      return fetch(A.endpoint + '/v1/run', { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + tok }, body: JSON.stringify({ task: 'translate', parts: rows.map(function (r) { return r.t; }) }) });
    }).then(function (r) { return r.text().then(function (t) { var out = t.trim().split('\n').map(function (l) { return JSON.parse(l); }), e = out.filter(function (y) { return y.error; })[0], z = out.filter(function (y) { return y.result; })[0]; if (e || !z) throw { msg: e && e.error }; return z.result.items; }); }).then(function (en) {
      done();
      var d = document.createElement('section'), full = function (t) { return esc(back(t.replace(/\[حكم (\d+)\]/g, function (m, i) { return long[i - 1] || m; }))); };
      d.className = 'al-en'; d.lang = 'en'; d.dir = 'ltr';
      d.innerHTML = '<p class="al-en-note">AI translation of the Arabic answer above, for convenience only. The Arabic text of the law prevails. General information, not legal advice.</p>' + rows.map(function (r, i) {
        return en[i] ? '<' + r.k + '>' + full(en[i]) + (r.c.length ? ' <sup>[' + r.c.join(', ') + ']</sup>' : '') + '</' + r.k + '>' : '<p lang="ar" dir="rtl">' + full(r.t) + '</p><p class="al-en-note">Not translated: the figures in the translation did not match the Arabic.</p>'; }).join('');
      $('.ask-acts', el).insertAdjacentElement('beforebegin', d); b.setAttribute('aria-pressed', 'true'); d.scrollIntoView({ block: 'nearest' });
    }).catch(function (e) { done((e && e.msg) || 'تعذرت الترجمة الآن. حاول بعد قليل.'); });
  }

  // ---------- مستندات المشترك بعد أن يعتمدها محامي المكتب ----------
  function mine() {
    if (busy) busy.abort(); conv = null; $('.al-side').classList.remove('open'); view();
    var m = $('.al-msgs'); m.innerHTML = '<p>جارٍ التحميل…</p>';
    C.db.collection('reviews').where('uid', '==', user.uid).where('status', '==', 'approved').get().then(function (q) {
      m.innerHTML = '<h2>مستنداتي المعتمدة</h2>' + (q.empty ? '<p>لا مستند معتمدًا بعد. ما أُحيل إلى المراجعة يظهر هنا بعد اعتماده.</p>' : '');
      q.docs.map(function (d) { var x = d.data(); x.ref = d.ref; return x; }).sort(function (a, b) { return String(b.done || '') < String(a.done || '') ? -1 : 1; }).forEach(function (r) {
        var blocks = []; try { blocks = JSON.parse(r.final); } catch (e) {}
        blocks = [{ k: 'small', r: [{ t: 'أعد الذكاء الاصطناعي هذه المسودة، وراجعها واعتمدها المحامي ' + (r.by || '') + '.' }] }].concat(blocks);
        var t = r.kind || 'مستند', el = document.createElement('details'); el.className = 'al-a ask-out';
        el.innerHTML = '<summary>' + esc(t) + ' <small>' + esc(String(r.done || '').slice(0, 10)) + '</small></summary><aside class="ask-warn"><p>أعد الذكاء الاصطناعي هذه المسودة، وراجعها واعتمدها المحامي ' + esc(r.by || '') + '.' + (r.note ? ' <b>ملاحظته:</b> ' + esc(r.note) : '') + '</p></aside><div class="al-doc">' + D.html(blocks) + '</div><div class="ask-acts"><button type="button" class="btn sm">تنزيل Word</button><button type="button" class="btn ghost sm" data-a="rm">حذف</button></div>';
        $('.ask-acts button', el).onclick = function () { ALDOCX.save(t, blocks); };
        $('[data-a=rm]', el).onclick = function () { sure(this, function () { r.ref.delete().then(function () { el.remove(); }, function () { say('تعذر الحذف الآن.'); }); }); }; m.appendChild(el);
      });
    }, function () { m.innerHTML = '<p>تعذر تحميل مستنداتك الآن.</p>'; });
  }

  // ---------- قراءة الملفات داخل المتصفح ----------
  function readFile(el) {
    var f = el.files[0], max = most(), st = { set textContent(t) { attached(t); } };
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
      var cut = t.length > max;
      input.doc = t.slice(0, max); input.file = f.name;
      st.textContent = 'قُرئ الملف' + (cut ? '، وأُخذ منه أول ' + max.toLocaleString('en') + ' حرف فقط.' : /^pdf$/i.test(ext) ? '. قد يختل ترتيب بعض الكلمات في ملفات PDF، فستراجع النص قبل إرساله.' : '. ستراجع النص قبل إرساله.');
    }).catch(function (e) { st.textContent = (e && e.msg) || 'تعذرت قراءة الملف. الصق النص يدويًا.'; }).then(function () { el.value = ''; });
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
  function start() {
    C = window.ALCTX;
    C.auth.onAuthStateChanged(function (u) {
      var was = user; user = u; me = { pro: false }; if (was && (!u || u.uid !== was.uid)) { conv = null; list = []; projects = []; NAMES = {}; }
      if (!u) { if (!A.live) { box.innerHTML = '<section class="ask-rev"><p>المساعد قيد الإعداد ولم يُفتح للعموم بعد. يمكنك الآن <a href="/search">البحث في الأنظمة والأحكام</a>.</p></section>'; return; } return shell(); }
      hash((u.email || '').trim().toLowerCase()).then(function (h) {
        me.pro = (A.pro || []).indexOf(h) >= 0;
        // المشترك وعضو المكتب: يُسأل العامل، فهو الذي يتحقق من الترخيص والاشتراك
        if (me.pro || !(A.offices || A.subs)) return;
        return u.getIdToken().then(function (t) { return fetch(A.endpoint + '/v1/me', { method: 'POST', headers: { Authorization: 'Bearer ' + t } }); })
          .then(function (r) { return r.ok ? r.json() : null; }).then(function (m) { if (m) me = m; }).catch(function () {});
      }).then(function () { return load(); }).then(function () {
        if (user !== u) return;
        if (!A.live && !me.pro) { box.innerHTML = '<section class="ask-rev"><p>المساعد قيد الإعداد ولم يُفتح للعموم بعد. يمكنك الآن <a href="/search">البحث في الأنظمة والأحكام</a>.</p></section>'; return; }
        shell();
      });
    });
  }
  function hash(t) { return crypto.subtle.digest('SHA-256', new TextEncoder().encode(t)).then(function (b) { return Array.prototype.map.call(new Uint8Array(b), function (x) { return ('0' + x.toString(16)).slice(-2); }).join(''); }); }
  // سؤال قادم من خانة البحث: يصل بعد علامة # فلا يبلغ أي خادم، ويُمحى من العنوان
  (function () { var m = /^#q=(.+)/.exec(location.hash); if (!m) return; try { input.text = decodeURIComponent(m[1]).slice(0, 30000); } catch (e) {} history.replaceState(null, '', location.pathname); })();
  if (window.ALCTX) start(); else {
    document.addEventListener('al-ready', start, { once: true });
    setTimeout(function () { if (!C) box.innerHTML = '<p>تعذر تحميل خدمة الدخول الآن. أعد تحميل الصفحة.</p>'; }, 15000);
  }
})();
