/* نموذج طلب الخدمة (/request) — يكتب الطلب في Firestore requests/{id} باسم المستخدم المسجل، ويعرض له طلباته السابقة وحالتها.
   الحقول وأطوالها مطابقة لـ validRequest في firestore.rules. لا دفع إلكتروني: الأتعاب والعقد بعد قبول الطلب. — الطلحي للمحاماة */
(function () {
  'use strict';
  var R = window.ALREQ || {}, box = document.getElementById('al-req'); if (!box) return;
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var ST = { 'new': 'وصلنا، ولسه ما راجعناه', review: 'نراجعه الحين', accepted: 'قبلناه، وباقي موافقتك على عقد الأتعاب', paid: 'مدفوع، ونشتغل عليه', done: 'مكتمل', declined: 'اعتذرنا عنه', refunded: 'رجّعنا المبلغ' };
  var AST = { accepted: 'مقبول، بانتظار موافقتك على شروط الباقة', paid: 'وصل السداد', done: 'مفعّلة' }; // حالات باقة المساعد
  var HST = { review: 'قيد المعالجة', accepted: 'قيد المعالجة', done: 'عولج', declined: 'أُغلق' }; // حالات بلاغ الدعم
  var INF = {}; (R.services || []).concat(R.plans || []).forEach(function (x) { if (x.p && R.days) INF[x.id] = x; });
  var SVC = {}; (R.services || []).concat(R.plans || [], R.ai || [], R.help || []).forEach(function (x) { SVC[x.id] = x.t; });
  var fmt = function (v) { var d = v && v.toDate ? v.toDate() : null; return d ? d.toLocaleDateString('ar-SA-u-ca-gregory-nu-latn', { year: 'numeric', month: 'short', day: 'numeric' }) : ''; };
  if (!R.live) { box.innerHTML = '<p>استقبال الطلبات غير مفعّل بعد، ويبدأ بعد تفعيل بوابة الدفع باسم الشركة واعتماد عقد الأتعاب.</p>'; return; }
  var C = null, user = null;
  function opts(a) { return (a || []).map(function (x) { return '<option value="' + esc(x.id) + '"' + (x.id === pick ? ' selected' : '') + '>' + esc(x.t) + '</option>'; }).join(''); }
  var pick = '';
  // الجوال: الأرقام العربية (٠-٩) والفارسية (۰-۹) تُحوَّل إلى الأرقام التي تقبلها القواعد، وعلامة + في أوله
  function phone(v) {
    v = String(v).replace(/[٠-٩]/g, function (c) { return c.charCodeAt(0) - 0x660; }).replace(/[۰-۹]/g, function (c) { return c.charCodeAt(0) - 0x6F0; });
    return (/[+＋]/.test(v) ? '+' : '') + v.replace(/\D/g, '');
  }
  function form() {
    pick = (location.search.match(/[?&]s=([a-z0-9-]+)/) || [])[1] || '';
    box.innerHTML = '<form class="req-f" novalidate>' +
      '<p class="ow-mu">مرسل الطلب: ' + esc(user.displayName || user.email || '') + '</p>' +
      '<label>الخدمة المطلوبة<select name="svc" required><option value="">اختر الخدمة</option>' +
      opts(R.services) + ((R.plans || []).length ? '<optgroup label="الاشتراك">' + opts(R.plans) + '</optgroup>' : '') + ((R.ai || []).length ? '<optgroup label="باقات المساعد النظامي">' + opts(R.ai) + '</optgroup>' : '') + ((R.help || []).length ? '<optgroup label="الدعم">' + opts(R.help) + '</optgroup>' : '') + '</select></label><dl class="rq-sum" aria-live="polite" hidden></dl>' +
      '<label>موضوع طلبك باختصار<input name="subject" maxlength="150" required></label>' +
      '<label>تفاصيل الطلب<textarea name="details" rows="7" maxlength="4000" required placeholder="اكتب لنا وش صار، ووش تبغى، وإذا فيه موعد أو مدة. ولا تكتب أرقام هوية أو حسابات."></textarea></label>' +
      '<label>أسماء الأطراف الثانية في الموضوع إذا فيه (عشان نفحص تعارض المصالح قبل ما نقبل)<input name="parties" maxlength="500" placeholder="مثال: شركة كذا، فلان بن فلان"></label>' +
      '<label>رقم جوالك<input name="phone" type="tel" inputmode="tel" dir="ltr" maxlength="20" required placeholder="05xxxxxxxx"></label>' +
      '<p class="note">نجمع هذه البيانات لدراسة طلبك وفحص تعارض المصالح والتواصل معك وإعداد عقد الأتعاب، ولا يطّلع عليها إلا المحامي ومن يعمل معه في الطلب، وتُحفظ في خدمة Firebase من Google وقد تُعالج خارج المملكة. التفاصيل ومدة الحفظ وحقوقك في <a href="/privacy" target="_blank">سياسة الخصوصية</a>.</p>' +
      '<label class="chk"><input type="checkbox" name="startNow"> أطلب البدء في تنفيذ الخدمة فور قبولها ودفع أتعابها، وأعلم أنني لا أملك العدول عنها متى اكتمل تنفيذها وسُلّمت إليّ. (اختياري: إن تركته لم يبدأ التنفيذ قبل انقضاء مدة العدول، وهي سبعة أيام من التعاقد)</label>' +
      '<label class="chk"><input type="checkbox" name="ok" required> اطلعتُ على <a href="/terms" target="_blank">الشروط والأحكام</a> و<a href="/privacy" target="_blank">سياسة الخصوصية</a>، وأعلم أن الطلب لا يُعد توكيلًا قبل قبوله وتوقيع عقد الأتعاب.</label>' +
      '<p class="req-msg" role="status"></p><button type="submit" class="btn">إرسال الطلب</button></form><div class="req-mine"></div>';
    var f = box.querySelector('form'), msg = box.querySelector('.req-msg');
    // نص جاهز من ملف قضية (static/desk.js): يراجعه المستخدم ولا يُرسل إلا بضغطه
    try { var pre = /[?&]from=(case|chat)/.test(location.search) && JSON.parse(sessionStorage.getItem('al_req') || 'null'); if (pre) { f.subject.value = String(pre.subject || '').slice(0, 150); f.details.value = String(pre.details || '').slice(0, 4000); msg.textContent = /from=chat/.test(location.search) ? 'نقلنا كلامك من الدردشة. راجعه وكمّل بياناتك، واحذف اللي ما تبغى ترسله.' : 'جهّزنا لك النص من ملف القضية. راجعه واكتب سؤالك، واحذف اللي ما تبغى ترسله.'; } } catch (x) {}
    // طلب الاشتراك: نص مبدئي يعدّله المشترك، ليُفعَّل على المكتب المسجل بالحساب نفسه (static/office-pro.js: sub)
    var PLAN = 'أبغى هذا الاشتراك، وتفعيله على حسابي هذا في برنامج إدارة المكتب.\nعدد المستخدمين المتوقع: ', AI = 'أرغب في تفعيل هذه الباقة على حسابي هذا.';
    var auto = '';
    f.svc.onchange = function () {
      var v = f.svc.value, t = /^plan-/.test(v) ? PLAN : /^ai-/.test(v) ? AI : '';
      if (f.details.value === auto) f.details.value = t; // ما كتبه المستخدم بيده لا يُمس
      if (!f.subject.value || Object.keys(SVC).some(function (k) { return SVC[k] === f.subject.value; })) f.subject.value = t ? SVC[v] || '' : '';
      var i = INF[v], sum = box.querySelector('.rq-sum'); sum.hidden = !i; // ما سيدفعه وما يحدث بعد الإرسال
      sum.innerHTML = i ? '<div><dt>السعر</dt><dd>' + esc(i.p) + '</dd></div><div><dt>' + (i.w ? 'التسليم' : 'يشمل') + '</dt><dd>' + esc(i.w || i.d) + '</dd></div><div><dt>بعد الإرسال</dt><dd>نرد عليك خلال ' + esc(R.days) + '، بعدها توافق على العقد وتوصلك طريقة السداد. وما يلزمك أي مبلغ قبل ما توافق على العقد.</dd></div>' : '';
      auto = t; [f.parties, f.startNow].forEach(function (x) { x.parentNode.style.display = /^(ai-|support$)/.test(v) ? 'none' : ''; }); // الباقة والبلاغ لا أطراف فيهما ولا عمل يُسلَّم
    }; f.svc.onchange();
    f.onsubmit = function (e) {
      e.preventDefault();
      var d = { svc: f.svc.value, subject: f.subject.value.trim(), details: f.details.value.trim(), phone: phone(f.phone.value), parties: f.parties.value.trim() };
      // يُسمّى أول حقل ناقص، ويُنقل إليه المؤشر
      var bad = [[!d.svc, 'svc', 'اختر الخدمة أو الاشتراك.'], [!d.subject, 'subject', 'اكتب موضوع طلبك.'], [d.details.length < 20, 'details', 'اكتب لنا تفاصيل أكثر شوي، 20 حرفًا على الأقل.'],
        [!/^\+?\d{9,15}$/.test(d.phone), 'phone', 'رقم الجوال مو صحيح. اكتبه كذا: 05xxxxxxxx.'], [!f.ok.checked, 'ok', 'باقي تعلّم على الإقرار بالاطلاع على الشروط قبل ما ترسل.']].filter(function (x) { return x[0]; })[0];
      if (bad) { msg.textContent = bad[2]; f.elements[bad[1]].focus(); return; }
      var b = f.querySelector('button'); b.disabled = true; msg.textContent = 'نرسل طلبك…';
      C.db.collection('requests').add({ uid: user.uid, name: (user.displayName || '').slice(0, 120), email: (user.email || '').slice(0, 254),
        svc: d.svc, subject: d.subject.slice(0, 150), details: d.details.slice(0, 4000), parties: d.parties.slice(0, 500), phone: d.phone, startNow: !!f.startNow.checked, status: 'new',
        at: C.firebase.firestore.FieldValue.serverTimestamp() })
        .then(function () { f.reset(); sessionStorage.removeItem('al_req'); msg.textContent = d.svc === 'support' ? 'وصل بلاغك لإدارة الموقع، وتقدر تتابعه تحت.' : 'وصل طلبك، ويعطيك العافية. المحامي يراجعه ويتواصل معك على جوالك أو بريدك.'; mine(); })
        .catch(function () { msg.textContent = 'ما قدرنا نرسل طلبك الحين. جرّب بعد شوي، أو كلّمنا من صفحة التواصل.'; })
        .then(function () { b.disabled = false; });
    };
    mine();
  }
  function mine() {
    var el = box.querySelector('.req-mine'); if (!el) return;
    C.db.collection('requests').where('uid', '==', user.uid).limit(50).get().then(function (s) {
      if (s.empty) { el.innerHTML = ''; return; }
      var all = []; s.forEach(function (d) { var x = d.data(); x.id = d.id; all.push(x); });
      all.sort(function (a, b) { return ((b.at && b.at.toMillis && b.at.toMillis()) || 0) - ((a.at && a.at.toMillis && a.at.toMillis()) || 0); });
      var li = []; all.forEach(function (x) { var ai = /^ai-/.test(x.svc), sup = x.svc === 'support', ver = sup ? '' : ai ? R.aiv : R.fee; li.push('<li><span>' + esc(x.subject) + '</span><small>' + esc(SVC[x.svc] || x.svc) + ' · ' + esc(fmt(x.at)) + ' · ' + esc(x.agreed && x.status === 'accepted' ? (ai ? 'وافقتَ على شروط الباقة' : 'وافقتَ على عقد الأتعاب') : (ai && AST[x.status]) || (sup && HST[x.status]) || ST[x.status] || x.status) + '</small>' +
        (x.status === 'accepted' && !x.agreed && ver && !x.withdrawn ? '<p><a href="' + (ai ? '/assistant-plans#terms' : '/fee-agreement') + '" target="_blank">' + (ai ? 'اقرأ شروط الباقة' : 'اقرأ عقد الأتعاب') + '</a> <button type="button" class="btn ghost rq-ok" data-ver="' + esc((ai ? 'ai-' : '') + ver) + '" data-id="' + esc(x.id) + '">' + (ai ? 'قرأت الشروط وأوافق عليها' : 'قرأت العقد وأوافق عليه') + '</button></p>' : '') +
        (x.agreed && x.status === 'accepted' && !x.withdrawn && /^https:\/\//.test(x.payUrl || '') ? '<p><a class="btn" href="' + esc(x.payUrl) + '" target="_blank" rel="noopener">' + (ai ? 'ادفع قيمة الباقة' : 'ادفع الأتعاب') + '</a></p>' : '') +
        (x.withdrawn ? '<p class="ow-mu">أبلغتَ بالعدول عن الطلب ' + esc(fmt(x.withdrawnAt)) + '، ويُرد ما دفعته خلال أربعة عشر يومًا وفق سياسة الإلغاء.</p>'
          : (!sup && x.status !== 'done' && x.status !== 'declined' && x.status !== 'refunded' ? '<p><button type="button" class="btn ghost rq-wd" data-id="' + esc(x.id) + '">العدول عن الطلب</button></p>' : '')) + '</li>'); });
      el.innerHTML = '<h2>طلباتك</h2><ul class="ow-list">' + li.join('') + '</ul>';
      Array.prototype.forEach.call(el.querySelectorAll('.rq-wd'), function (b) {
        b.onclick = function () {
          if (!window.confirm('تأكيد العدول عن هذا الطلب؟ يُحفظ إبلاغك بتاريخه، ويُرد ما دفعته وفق سياسة الإلغاء.')) return;
          b.disabled = true;
          C.db.collection('requests').doc(b.getAttribute('data-id')).update({ withdrawn: true, withdrawnAt: C.firebase.firestore.FieldValue.serverTimestamp() })
            .then(mine).catch(function () { b.disabled = false; b.textContent = 'ما انحفظ، جرّب مرة ثانية'; });
        };
      });
      Array.prototype.forEach.call(el.querySelectorAll('.rq-ok'), function (b) {
        b.onclick = function () {
          b.disabled = true;
          C.db.collection('requests').doc(b.getAttribute('data-id')).update({ agreed: true, agreedAt: C.firebase.firestore.FieldValue.serverTimestamp(), agreedVer: b.getAttribute('data-ver').slice(0, 20) })
            .then(mine).catch(function () { b.disabled = false; b.textContent = 'ما انحفظ، جرّب مرة ثانية'; });
        };
      });
    }).catch(function () { el.innerHTML = ''; });
  }
  function start() {
    C = window.ALCTX;
    C.auth.onAuthStateChanged(function (u) {
      user = u;
      if (u) return form();
      box.innerHTML = '<p>سجّل دخولك أول، عشان نربط الطلب بحسابك ونتواصل معك.</p><button type="button" class="btn">تسجيل الدخول / إنشاء حساب</button>';
      box.querySelector('button').onclick = C.login;
    });
  }
  if (window.ALCTX) start(); else {
    document.addEventListener('al-ready', start, { once: true });
    setTimeout(function () { if (!C) box.innerHTML = '<p>ما اشتغلت خدمة الدخول الحين. حدّث الصفحة أو كلّمنا من <a href="/contact">صفحة التواصل</a>.</p>'; }, 15000);
  }
})();
