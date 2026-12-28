/* الحساب والتسجيل (Firebase Auth + Firestore): الدخول بـGoogle وفيسبوك والبريد، وحفظ المواد والملاحظات، وحجب اختياري لبقية النص — كبسولات قانونية */
(function () {
  'use strict';
  var C = window.ALAUTH; if (!C || !C.firebase || !C.firebase.apiKey) return;
  var V = '10.12.2', base = 'https://www.gstatic.com/firebasejs/' + V + '/';
  var law = document.querySelector('.law'), slug = law ? (law.getAttribute('data-law') || '') : '';
  var KEY = 'al_signed', user = null, db = null, auth = null, items = {};
  // النشرة البريدية: news في users/{uid} (true مشترك، false رفض أو ألغى، وغيابها = لم يُسأل). C.news: optin | all | off
  var NEWS = C.news || 'off', newsPref, NK = 'al_news_asked';
  var gated = law ? law.querySelectorAll('.law-art.gated') : [];
  var $ = function (t, a, h) { var e = document.createElement(t); for (var k in (a || {})) e.setAttribute(k, a[k]); if (h != null) e.innerHTML = h; return e; };
  var esc = function (s) { return String(s || '').replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };

  // ---- الحجب: يُطبَّق فورًا ما لم يكن الزائر مسجلًا في هذا المتصفح، ثم يُصحَّح بعد التحقق ----
  var wall = null;
  function lock(on) {
    if (!gated.length) return;
    document.documentElement.classList.toggle('al-locked', on);
    if (on && !wall) {
      wall = $('div', { 'class': 'al-wall' }, '<b>كمّل قراءة النظام مجانًا</b><p>سجّل دخولك بحساب Google أو ببريدك، وتفتح لك بقية المواد، وتحفظ اللي يهمك وتكتب عليه ملاحظاتك.</p><button type="button" class="btn">تسجيل الدخول / إنشاء حساب</button>');
      wall.querySelector('button').onclick = openModal;
      gated[0].parentNode.insertBefore(wall, gated[0]);
      for (var e = wall.nextElementSibling; e; e = e.nextElementSibling) e.classList.add('al-after');
    }
    if (wall) wall.hidden = !on;
  }
  // ---- الأدوات والحاسبات: النموذج ظاهر للجميع، وزر الحساب يطلب الدخول ثم يُكمل الحساب تلقائيًا ----
  var pendingCalc = null;
  if (C.tools) document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('form.eos button[id$="go"]');
    if (!b || user) return;
    e.preventDefault(); e.stopImmediatePropagation();
    pendingCalc = b; openModal('سجّل دخولك مجانًا وشوف نتيجة حسابك');
  }, true);
  lock(!localStorage.getItem(KEY));

  // ---- زر الحساب في الرأس ----
  var hbs = document.querySelectorAll('a.acct');
  Array.prototype.forEach.call(hbs, function (h) { h.addEventListener('click', function (e) { if (!user) { e.preventDefault(); openModal(); } }); });

  // ---- نافذة الدخول ----
  var modal = null;
  function openModal(title) {
    if (typeof title !== 'string') title = '';
    if (!auth) { pending = title || true; return; }
    if (!modal) {
      modal = $('dialog', { 'class': 'al-modal', 'dir': 'rtl' },
        '<form method="dialog" class="x"><button aria-label="إغلاق">×</button></form><h2>ادخل على حسابك</h2>' +
        '<button type="button" class="al-p g" data-p="google">كمّل بحساب Google</button>' +
        ((C.facebook || /[?&]fbtest=1/.test(location.search)) ? '<button type="button" class="al-p f" data-p="facebook">كمّل بحساب فيسبوك</button>' : '') +
        '<p class="or">أو بالبريد الإلكتروني</p><form class="al-em"><input type="email" required placeholder="البريد الإلكتروني" autocomplete="email">' +
        '<input type="password" required minlength="8" placeholder="كلمة المرور (8 أحرف فأكثر)" autocomplete="current-password">' +
        '<div class="row"><button type="submit" class="btn" data-m="in">دخول</button><button type="submit" class="btn ghost" data-m="up">إنشاء حساب</button></div>' +
        '<a href="#" class="fp">نسيت كلمة المرور؟</a></form><p class="msg" aria-live="polite"></p>' +
        '<p class="pp">بالتسجيل توافق على <a href="/privacy">سياسة الخصوصية</a>. نحفظ اسمك وبريدك وما تحفظه بنفسك من مواد وملاحظات وملفات ومواعيد، وتصلك رسالة يومية بالجديد يمكنك إيقافها في أي وقت.</p>');
      document.body.appendChild(modal);
      var msg = modal.querySelector('.msg'), f = modal.querySelector('.al-em'), mode = 'in';
      var err = function (e) {
        var m = { 'auth/invalid-credential': 'البريد أو كلمة المرور مو صحيحة.', 'auth/wrong-password': 'كلمة المرور مو صحيحة.', 'auth/user-not-found': 'ما فيه حساب بهذا البريد. اضغط "إنشاء حساب".',
          'auth/email-already-in-use': 'هذا البريد مسجّل عندنا. اضغط "دخول".', 'auth/weak-password': 'كلمة المرور ضعيفة، قوّها شوي.', 'auth/popup-closed-by-user': 'تقفّلت نافذة الدخول قبل ما تكمّل.',
          'auth/account-exists-with-different-credential': 'هذا البريد مسجّل بطريقة دخول ثانية، ادخل منها.', 'auth/too-many-requests': 'محاولات كثيرة. انتظر شوي وجرّب.' }[e && e.code];
        msg.textContent = m || 'ما ضبطت معنا. جرّب مرة ثانية.';
      };
      Array.prototype.forEach.call(modal.querySelectorAll('.al-p'), function (b) {
        b.onclick = function () {
          var p = b.getAttribute('data-p') === 'google' ? new firebase.auth.GoogleAuthProvider() : new firebase.auth.FacebookAuthProvider();
          auth.signInWithPopup(p).then(function () { modal.close(); }).catch(function (e) {
            if (e && (e.code === 'auth/popup-blocked' || e.code === 'auth/operation-not-supported-in-this-environment')) return auth.signInWithRedirect(p);
            err(e);
          });
        };
      });
      Array.prototype.forEach.call(f.querySelectorAll('button[type=submit]'), function (b) { b.onclick = function () { mode = b.getAttribute('data-m'); }; });
      if (NEWU) { // زر الإنشاء أولًا، وهو ما يُرسله مفتاح Enter
        var up = f.querySelector('[data-m=up]'), sn = f.querySelector('[data-m=in]'); up.className = 'btn'; sn.className = 'btn ghost'; sn.textContent = 'عندي حساب'; up.parentNode.insertBefore(up, sn); mode = 'up';
        f.elements[1].setAttribute('autocomplete', 'new-password');
      }
      f.onsubmit = function (e) {
        e.preventDefault(); msg.textContent = '';
        var em = f.elements[0].value.trim(), pw = f.elements[1].value;
        (mode === 'up' ? auth.createUserWithEmailAndPassword(em, pw).then(function (r) { r.user.sendEmailVerification().catch(function () {}); }) : auth.signInWithEmailAndPassword(em, pw))
          .then(function () { modal.close(); }).catch(err);
      };
      modal.querySelector('.fp').onclick = function (e) {
        e.preventDefault(); var em = f.elements[0].value.trim();
        if (!em) { msg.textContent = 'اكتب بريدك أول.'; return; }
        auth.sendPasswordResetEmail(em).then(function () { msg.textContent = 'أرسلنا لك رابط إعادة التعيين على بريدك.'; }).catch(err);
      };
    }
    modal.querySelector('h2').textContent = title || 'ادخل على حسابك';
    modal.showModal ? modal.showModal() : modal.setAttribute('open', '');
  }
  var pending = false;

  // ---- مكتب المشترك (static/desk.js): يُحمَّل بعد الدخول، والأزرار ظاهرة للجميع وتطلب الدخول ----
  var alertsPref, afterLogin = null, deskP = null, renderT = null;
  function need(title, f) { if (user && window.ALDESK && ALDESK.isReady()) return f(); afterLogin = f; if (!user) openModal(title); }
  function deskOn(u) {
    if (!deskP) deskP = new Promise(function (ok, no) { var s = document.createElement('script'); s.src = '/static/desk.js?v=' + (C.ver || ''); s.onload = ok; s.onerror = no; document.head.appendChild(s); });
    deskP.then(function () {
      if (user !== u) return;
      return ALDESK.init({ user: u, db: db, firebase: firebase, items: items, slug: slug, title: ((document.querySelector('h1') || {}).textContent || '').trim(),
        render: function () { clearTimeout(renderT); renderT = setTimeout(drawDesk, 0); }, changed: syncArt, alerts: function () { return alertsPref !== false; },
        setAlerts: function (v) { return db.collection('users').doc(u.uid).set({ alerts: !!v }, { merge: true }).then(function () { alertsPref = !!v; }); } })
        .then(function () { if (user === u && afterLogin) { var f = afterLogin; afterLogin = null; f(); } });
    }).catch(function () { deskP = null; });
  }
  function drawDesk() { var r = document.getElementById('al-desk'); if (r && user && window.ALDESK) ALDESK.render(r); }
  function syncArt(id) { // تحديث زر الحفظ بعد إضافة المادة إلى ملف أو تظليلها
    if (!law || id.indexOf(slug + '#') !== 0) return; var a = document.getElementById(id.slice(slug.length + 1)), sv = a && a.querySelector('.al-tools .sv');
    if (sv) { sv.textContent = '★ محفوظة'; sv.setAttribute('aria-pressed', 'true'); }
  }
  if (law && slug) {
    var prw = document.querySelector('.prw') || (function () { var w = $('div', { 'class': 'prw' }), i = document.querySelector('ul.info'); if (i) i.after(w); return w; })();
    var fb = $('button', { type: 'button', 'class': 'prl flw', 'aria-pressed': 'false' }, '🔔 تابع تعديلاتها'), wb = $('button', { type: 'button', 'class': 'prl wdl' }, 'تنزيل Word');
    fb.onclick = function () { need('سجّل دخولك عشان تتابع هذه الوثيقة', function () { ALDESK.toggleLaw(); }); };
    wb.onclick = function () { need('سجّل دخولك عشان تنزّل النص Word', function () { ALDESK.exportLaw(null); }); };
    var prr = prw.querySelector('.prr'); prw.insertBefore(fb, prr); prw.insertBefore(wb, prr);
    if (prr) { // نطاق المواد نفسه المستعمل في الطباعة
      var rw = $('button', { type: 'button' }, 'Word'); prr.insertBefore(rw, prr.querySelector('small'));
      rw.onclick = function () {
        var i = prr.querySelectorAll('input'), x = parseInt(i[0].value, 10), y = parseInt(i[1].value, 10) || x, m = prr.querySelector('small'), z; if (y < x) { z = x; x = y; y = z; }
        var all = Array.prototype.slice.call(law.querySelectorAll('.law-art')), p = all.indexOf(document.getElementById('a' + x)), q = all.lastIndexOf(document.getElementById('a' + y));
        if (!x || p < 0 || q < p) { m.textContent = 'اكتب أرقام مواد موجودة في هذه الوثيقة.'; return; } m.textContent = '';
        need('سجّل دخولك عشان تنزّل المواد Word', function () { ALDESK.exportLaw(all.slice(p, q + 1), x === y ? 'المادة (' + x + ')' : 'المواد من (' + x + ') إلى (' + y + ')'); });
      };
    }
  }
  // الأوامر والقرارات وصفحات المواد والأحكام: زر «ملف قضية»
  function pickBtn(cls, f) { var b = $('button', { type: 'button', 'class': cls }, '📁 ملف قضية'); b.onclick = function () { need('سجّل دخولك عشان تضيفها لملف قضية', function () { ALDESK.picker(f()); }); }; return b; }
  (function () {
    var path = location.pathname.replace(/\.html$/, ''), order = document.querySelector('article.order .otab'), md = document.querySelector('.law-art.madda'), h1 = ((document.querySelector('h1') || {}).textContent || '').trim();
    var mk = function (kind, label) { return function () { return { law: '@doc', title: h1, aid: path.slice(0, 700), label: label || '', url: path, kind: kind }; }; };
    if (order) { var lb = Array.prototype.map.call(order.querySelectorAll('tr'), function (t) { return [t.cells[0].textContent, t.cells[1].textContent]; }).filter(function (x) { return /نوع المستند|رقم المستند|تاريخ المستند|الجهة/.test(x[0]); }).map(function (x) { return x[1]; }).join('، '); order.after(pickBtn('btn sm dk-sv', mk('order', lb.slice(0, 300)))); }
    else if (md && /^\/madda\//.test(path)) md.after(pickBtn('btn sm dk-sv', mk('madda', 'صفحة مادة')));
    Array.prototype.forEach.call(document.querySelectorAll('.plist .pc'), function (li) {
      var a = li.querySelector('a.psrc'), h = li.querySelector('.prh'); if (!a || !h || !/^https:/.test(a.href) || a.href.length > 690) return;
      a.after(pickBtn('dk-pc', function () { return { law: '@doc', title: h.textContent.replace(/\s+/g, ' ').trim().slice(0, 500), aid: a.href, label: 'حكم قضائي منشور', url: a.href, kind: 'ruling' }; }));
    });
  })();

  // ---- حفظ المواد والملاحظات في صفحة النظام ----
  function col() { return db.collection('users').doc(user.uid).collection('items'); }
  function decorate() {
    if (!law) return;
    var title = (document.querySelector('h1') || {}).textContent || '';
    Array.prototype.forEach.call(law.querySelectorAll('.law-art'), function (a) {
      var h = a.querySelector('.ah'); if (!h || a.querySelector('.al-tools')) return;
      var id = slug + '#' + a.id, it = items[id];
      var t = $('div', { 'class': 'al-tools' }, '<button type="button" class="sv" aria-pressed="' + (!!it) + '">' + (it ? '★ محفوظة' : '☆ احفظ المادة') + '</button><button type="button" class="nt">✎ ملاحظة</button><button type="button" class="fl">📁 ملف قضية</button>' +
        '<div class="al-note"' + (it && it.note ? '' : ' hidden') + '><textarea rows="3" placeholder="ملاحظتك على هذه المادة (ما يشوفها غيرك)">' + esc(it && it.note) + '</textarea><button type="button" class="btn">حفظ الملاحظة</button></div>');
      (a.querySelector('.ahd') || h).insertAdjacentElement('afterend', t);
      var sv = t.querySelector('.sv'), box = t.querySelector('.al-note'), ta = box.querySelector('textarea');
      var docId = encodeURIComponent(id).replace(/\./g, '%2E');
      var put = function (note) {
        var d = { law: slug, title: title, aid: a.id, label: (h.querySelector('a') || h).textContent, note: note || '', at: firebase.firestore.FieldValue.serverTimestamp() };
        return col().doc(docId).set(d, { merge: true }).then(function () { items[id] = Object.assign(items[id] || {}, d); sv.textContent = '★ محفوظة'; sv.setAttribute('aria-pressed', 'true'); });
      };
      sv.onclick = function () {
        var o = items[id]; if (o && (o.note || (o.hl && o.hl !== '[]') || (o.folders || []).length) && !window.confirm('إذا ألغيت الحفظ تنحذف ملاحظتك وتظليلك على هذه المادة، وتطلع من ملفات القضايا. تكمّل؟')) return;
        if (o) col().doc(docId).delete().then(function () { delete items[id]; ta.value = ''; if (window.ALDESK) ALDESK.repaint(a); sv.textContent = '☆ احفظ المادة'; sv.setAttribute('aria-pressed', 'false'); });
        else put(ta.value);
      };
      t.querySelector('.fl').onclick = function () { need('', function () { ALDESK.picker(ALDESK.base(a)); }); };
      t.querySelector('.nt').onclick = function () { box.hidden = !box.hidden; if (!box.hidden) ta.focus(); };
      box.querySelector('.btn').onclick = function () { var b = this; put(ta.value).then(function () { b.textContent = 'حُفظت ✓'; setTimeout(function () { b.textContent = 'حفظ الملاحظة'; }, 1500); }); };
    });
  }
  function undecorate() { Array.prototype.forEach.call(document.querySelectorAll('.al-tools'), function (t) { t.remove(); }); }

  // ---- صفحة «حسابي» ----
  // آخر الأنظمة التي تصفحها الزائر تُحفظ في متصفحه فقط (لا تُرسل لأي خادم)
  var RK = 'al_recent';
  function recent() { try { return JSON.parse(localStorage.getItem(RK) || '[]'); } catch (e) { return []; } }
  if (law && slug) {
    try {
      var rt = ((document.querySelector('h1') || {}).textContent || '').trim();
      var rl = recent().filter(function (r) { return r.s !== slug; }); rl.unshift({ s: slug, t: rt, at: Date.now() });
      localStorage.setItem(RK, JSON.stringify(rl.slice(0, 8)));
    } catch (e) {}
  }
  var PROV = { 'google.com': 'Google', 'facebook.com': 'فيسبوك', 'password': 'البريد الإلكتروني' };
  var QUICK = [['/saudi-laws/', '📚', 'مكتبة الأنظمة'], ['/tools/end-of-service', '💼', 'الحاسبة العمالية'], ['/tools/mawarith', '⚖', 'حاسبة المواريث'],
    ['/templates/', '📝', 'النماذج الإرشادية'], ['/tools/deadlines', '⏳', 'حاسبة المهل'], ['/bankruptcy/', '🏛', 'دليل الإفلاس'], ['/articles/', '💡', 'الكبسولات']];
  function fmtDate(v) { try { var d = v && v.toDate ? v.toDate() : (v ? new Date(v) : null); return d ? d.toLocaleDateString('ar-SA-u-ca-gregory', { year: 'numeric', month: 'long', day: 'numeric' }) : ''; } catch (e) { return ''; } }
  function lawUrl(s) { return '/saudi-laws/' + encodeURIComponent(s); }
  function itemUrl(d) { var u = d.law === '@doc' ? String(d.url || '') : lawUrl(d.law) + '#' + d.aid; return /^(https:\/\/|\/(?!\/))/.test(u) ? u : '#'; }
  function recentHtml() {
    var r = recent(); if (!r.length) return '';
    return '<section class="acc-card"><h2>آخر اللي تصفّحته</h2><ul class="acc-recent">' + r.map(function (x) {
      return '<li><a href="' + lawUrl(x.s) + '">' + esc(x.t || x.s) + '</a><small>' + esc(fmtDate(x.at)) + '</small></li>'; }).join('') + '</ul></section>';
  }
  function quickHtml() {
    return '<section class="acc-card"><h2>اختصارات</h2><div class="acc-quick">' + QUICK.map(function (q) {
      return '<a href="' + q[0] + '"><span>' + q[1] + '</span>' + q[2] + '</a>'; }).join('') + '</div></section>';
  }
  function account() {
    var box = document.getElementById('al-account'); if (!box) return;
    if (!user) {
      box.innerHTML = '<section class="acc-hero"><h2>حساب مجاني يفتح لك المكتبة كاملة</h2><ul class="acc-ben">' +
        '<li><b>📚 نصوص الأنظمة كاملة</b>كل مواد الأنظمة واللوائح، بدون حد.</li>' +
        '<li><b>🧮 نتائج الحاسبات</b>الحاسبة العمالية والمواريث وحاسبات الإفلاس.</li>' +
        '<li><b>★ مفضلتك</b>احفظ المواد اللي تهمك وارجع لها من أي جهاز.</li>' +
        '<li><b>✎ ملاحظات وتظليل</b>اكتب وظلّل على أي مادة، وما يشوفها غيرك.</li>' +
        '<li><b>📁 ملفات القضايا</b>اجمع مواد القضية وأحكامها ومواعيدها، ونزّلها Word بالإحالات، وشاركها مع فريقك.</li>' +
        '<li><b>🔔 متابعة وتنبيه</b>تابع نظام أو موضوع، ونرسل لك إذا تغيّر نصه أو قرّب موعدك.</li></ul>' +
        '<button type="button" class="btn">تسجيل الدخول / إنشاء حساب</button><p class="acc-small">الدخول بحساب Google أو ببريدك الإلكتروني. اطلع على <a href="/privacy">سياسة الخصوصية</a>.</p></section>' +
        recentHtml() + quickHtml();
      box.querySelector('.acc-hero button').onclick = function () { openModal(); }; return;
    }
    var list = Object.keys(items).map(function (k) { return items[k]; });
    var notes = list.filter(function (d) { return d.note; }).length;
    var laws = {}; list.forEach(function (d) { (laws[d.law] = laws[d.law] || { t: d.law === '@doc' ? 'أحكام ووثائق أخرى' : d.title, a: [] }).a.push(d); });
    var lawKeys = Object.keys(laws), lawN = lawKeys.filter(function (k) { return k !== '@doc'; }).length;
    var pid = (user.providerData[0] || {}).providerId || '';
    var name = user.displayName || (user.email || '').split('@')[0];
    var av = user.photoURL ? '<img src="' + esc(user.photoURL) + '" alt="" referrerpolicy="no-referrer">' : '<span>' + esc((name || '؟').trim().charAt(0)) + '</span>';
    var verify = (pid === 'password' && !user.emailVerified) ? '<p class="acc-warn">بريدك لسه ما تأكّد. <button type="button" class="lnk vr">أرسل لي رسالة التأكيد مرة ثانية</button></p>' : '';
    var groups = lawKeys.length ? lawKeys.map(function (k) {
      var g = laws[k];
      g.a.sort(function (x, y) { return (parseInt(String(x.aid).replace(/\D/g, ''), 10) || 0) - (parseInt(String(y.aid).replace(/\D/g, ''), 10) || 0); });
      return '<details class="acc-law" open data-q="' + esc((g.t + ' ' + g.a.map(function (d) { return d.label + ' ' + (d.note || ''); }).join(' ')).toLowerCase()) + '"><summary>' + (k === '@doc' ? '<span>' + esc(g.t) + '</span>' : '<a href="' + lawUrl(k) + '">' + esc(g.t) + '</a>') + '<em>' + g.a.length + '</em></summary><ul>' +
        g.a.map(function (d) {
          return '<li data-id="' + esc(d.law + '#' + d.aid) + '"><div class="h"><a href="' + esc(itemUrl(d)) + '">' + esc(d.law === '@doc' ? d.title : d.label) + '</a>' +
            '<span class="ops"><button type="button" class="lnk en">' + (d.note ? 'تعديل الملاحظة' : 'إضافة ملاحظة') + '</button><button type="button" class="lnk rm">إزالة</button></span></div>' +
            (window.ALDESK ? ALDESK.hlHtml(d) : '') + (d.note ? '<p class="nt">' + esc(d.note).replace(/\n/g, '<br>') + '</p>' : '') +
            '<div class="ed" hidden><textarea rows="3">' + esc(d.note) + '</textarea><button type="button" class="btn sm">حفظ</button></div></li>';
        }).join('') + '</ul></details>';
    }).join('') : '<p class="acc-empty">لسه ما حفظت أي مادة. افتح أي نظام من <a href="/saudi-laws/">مكتبة الأنظمة</a> واضغط "☆ احفظ المادة" تحت عنوانها.</p>';
    box.innerHTML =
      '<section class="acc-prof"><div class="av">' + av + '</div><div class="who"><b>' + esc(name) + '</b><small>' + esc(user.email || '') + '</small>' +
      '<small>الدخول عبر ' + esc(PROV[pid] || pid) + (user.metadata && user.metadata.creationTime ? ' · عضو منذ ' + esc(fmtDate(user.metadata.creationTime)) : '') + '</small></div>' +
      '<button type="button" class="btn ghost out">تسجيل الخروج</button></section>' + verify +
      '<div class="acc-stats"><div><b>' + list.length + '</b>مادة محفوظة</div><div><b>' + notes + '</b>ملاحظة</div><div><b>' + lawN + '</b>نظامًا</div></div>' +
      '<div id="al-desk" class="al-desk"></div><section class="acc-card"><div class="acc-hd"><h2>المواد المحفوظة وملاحظاتك</h2>' + (list.length > 3 ? '<input type="search" class="acc-q" placeholder="ابحث في محفوظاتك…" aria-label="ابحث في محفوظاتك">' : '') + '</div>' + groups + '</section>' +
      recentHtml() + quickHtml() +
      '<section class="acc-card"><h2>إعدادات الحساب</h2><div class="acc-set">' +
      (NEWS !== 'off' ? '<label class="acc-nw"><input type="checkbox" class="nw"' + (newsOn() ? ' checked' : '') + '> أرسلوا لي على بريدي الجديد من الأنظمة واللوائح والأوامر والقرارات والكبسولات (رسالة وحدة في اليوم إذا فيه جديد)</label>' : '') +
      '<label>الاسم الظاهر<span><input type="text" class="nm" maxlength="60" value="' + esc(user.displayName || '') + '"><button type="button" class="btn sm sn">حفظ</button></span></label>' +
      (pid === 'password' ? '<p><button type="button" class="lnk pw">تغيير كلمة المرور</button> (نرسل رابط التغيير إلى بريدك)</p>' : '') +
      '<p><button type="button" class="lnk ex">تنزيل نسخة من بياناتي</button> (ملف JSON بمحفوظاتك وملاحظاتك وملفاتك ومواعيدك)</p>' +
      '<p><button type="button" class="lnk danger del">حذف حسابي وبياناتي نهائيًا</button></p><p class="acc-msg" aria-live="polite"></p></div></section>';
    drawDesk();
    var amsg = box.querySelector('.acc-msg'), say = function (t) { amsg.textContent = t; };
    box.querySelector('.out').onclick = function () {
      // نسخة برنامج المكتب للقراءة دون إنترنت، إن فُعّلت على هذا الجهاز، تُمحى مع الخروج
      try { if (localStorage.getItem('of_off')) { localStorage.removeItem('of_off'); indexedDB.deleteDatabase('firestore/[DEFAULT]/' + firebase.app().options.projectId + '/main'); caches.delete('al-office'); } } catch (e) {}
      auth.signOut();
    };
    var nw = box.querySelector('.nw'); if (nw) nw.onchange = function () { setNews(nw.checked).then(function () { say(nw.checked ? 'أبشر، بيوصلك الجديد على بريدك.' : 'أوقفنا رسائل البريد.'); }).catch(function () { nw.checked = !nw.checked; say('ما انحفظ، جرّب مرة ثانية.'); }); };
    var vr = box.querySelector('.vr'); if (vr) vr.onclick = function () { user.sendEmailVerification().then(function () { vr.parentNode.textContent = 'أرسلنا لك رسالة التأكيد على بريدك.'; }).catch(function () { vr.parentNode.textContent = 'ما قدرنا نرسلها الحين، جرّب بعد شوي.'; }); };
    var q = box.querySelector('.acc-q'); if (q) q.oninput = function () { var v = q.value.trim().toLowerCase(); Array.prototype.forEach.call(box.querySelectorAll('.acc-law'), function (d) { d.hidden = v && d.getAttribute('data-q').indexOf(v) < 0; }); };
    Array.prototype.forEach.call(box.querySelectorAll('.acc-law li[data-id]'), function (li) {
      var id = li.getAttribute('data-id'), d = items[id], docId = encodeURIComponent(id).replace(/\./g, '%2E'), ed = li.querySelector('.ed');
      li.querySelector('.en').onclick = function () { ed.hidden = !ed.hidden; if (!ed.hidden) ed.querySelector('textarea').focus(); };
      ed.querySelector('.btn').onclick = function () { var n = ed.querySelector('textarea').value; col().doc(docId).update({ note: n }).then(function () { d.note = n; account(); }).catch(function () { say('ما انحفظت الملاحظة.'); }); };
      li.querySelector('.rm').onclick = function () { col().doc(docId).delete().then(function () { delete items[id]; account(); }).catch(function () { say('ما انحذفت، جرّب مرة ثانية.'); }); };
    });
    box.querySelector('.sn').onclick = function () { var n = box.querySelector('.nm').value.trim(); user.updateProfile({ displayName: n }).then(function () { db.collection('users').doc(user.uid).set({ name: n }, { merge: true }).catch(function () {}); onHeader(user); account(); }).catch(function () { say('ما انحفظ الاسم.'); }); };
    var pw = box.querySelector('.pw'); if (pw) pw.onclick = function () { auth.sendPasswordResetEmail(user.email).then(function () { say('أرسلنا لك رابط تغيير كلمة المرور على بريدك.'); }).catch(function () { say('ما قدرنا نرسله الحين.'); }); };
    box.querySelector('.ex').onclick = function () {
      var data = { name: user.displayName || '', email: user.email || '', provider: pid, exported: new Date().toISOString(), items: list.map(function (d) { return { law: d.law, title: d.title, article: d.label, anchor: d.aid, note: d.note || '', highlights: d.hl || '', url: d.url || '', folders: d.folders || [] }; }), desk: window.ALDESK ? ALDESK.dump() : {} };
      var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })); a.download = 'arablawyers-my-data.json'; document.body.appendChild(a); a.click(); a.remove();
    };
    box.querySelector('.del').onclick = function () {
      if (!window.confirm('بينحذف حسابك وكل اللي حفظته نهائيًا، وما يرجع. تكمّل؟')) return;
      if (!window.ALDESK) { say('الصفحة لسه ما كمّلت تحميل. حدّثها ثم احذف.'); return; }
      // عضو المكتب يغادره أو يغلقه من /office أولًا، حتى لا يبقى مكتب بلا مدير
      db.collection('offices').where('uids', 'array-contains', user.uid).get().then(function (o) { if (!o.empty) throw { code: 'office' }; return ALDESK.wipeAll(); }).then(function () { return ALDESK.wipe(col()); }).then(function () { return db.collection('users').doc(user.uid).delete(); })
        .then(function () { return user.delete(); })
        .catch(function (e) { say(e && e.code === 'office' ? 'أنت عضو في مكتب ببرنامج إدارة المكتب. اطلع منه أو أغلقه من إعداداته (/office) ثم احذف حسابك.' : e && e.code === 'auth/requires-recent-login' ? 'لأمان حسابك، اطلع وادخل من جديد، ثم احذف.' : 'ما انحذف، جرّب مرة ثانية.'); });
    };
  }
  // ---- النشرة البريدية ----
  function newsOn() { return NEWS === 'all' ? newsPref !== false : newsPref === true; }
  function setNews(on) {
    return db.collection('users').doc(user.uid).set({ news: !!on, newsAt: firebase.firestore.FieldValue.serverTimestamp() }, { merge: true })
      .then(function () { newsPref = !!on; try { localStorage.setItem(NK, '1'); } catch (e) {} });
  }
  var unsub = /[?&]unsub=1/.test(location.search) && !!document.getElementById('al-account');
  if (unsub && !localStorage.getItem(KEY)) setTimeout(function () { openModal('سجّل دخولك عشان نوقف رسائل البريد'); }, 0);
  // العودة إلى برنامج المكتب أو صفحة العميل بعد الدخول، ولا يُقبل غيرهما
  var NEXT = document.getElementById('al-account') ? (location.search.match(/[?&]next=(\/office|\/client)(?:&|$)/) || [])[1] : '';
  // من شاشة بداية البرنامج (new=1): الزائر جديد، فيُقدَّم إنشاء الحساب على الدخول
  var NEWU = NEXT === '/office' && /[?&]new=1(?:&|$)/.test(location.search);
  if (NEXT && !localStorage.getItem(KEY)) setTimeout(function () { openModal(NEWU ? 'أنشئ حسابك وابدأ التجربة' : 'سجّل دخولك عشان تكمّل'); }, 0);
  function newsFlow() {
    if (NEWS === 'off' || !user) return;
    if (unsub) {
      unsub = false;
      if (/unsub=1a/.test(location.search)) { db.collection('users').doc(user.uid).set({ alerts: false }, { merge: true }).then(function () { alertsPref = false; account(); var m = document.querySelector('.acc-msg'); if (m) m.textContent = 'أوقفنا تنبيهات المتابعة والمواعيد.'; }).catch(function () {}); return; }
      setNews(false).then(function () { account(); var m = document.querySelector('.acc-msg'); if (m) m.textContent = 'أوقفنا رسائل البريد. وتقدر ترجّعها من هنا متى ما بغيت.'; var b = document.querySelector('.acc-nw'); if (b) b.scrollIntoView({ block: 'center' }); }).catch(function () {});
      return;
    }
    account();
    if (NEWS !== 'optin' || newsPref !== undefined || !user.email || localStorage.getItem(NK) || document.querySelector('.al-nbar')) return;
    var bar = $('div', { 'class': 'al-nbar', 'role': 'region', 'aria-label': 'النشرة البريدية', 'dir': 'rtl' },
      '<p><b>📬 تبغى الجديد يوصلك على بريدك؟</b> الأنظمة واللوائح الجديدة والأوامر والقرارات والكبسولات، في رسالة وحدة باليوم إذا فيه جديد، وتوقفها متى ما بغيت.</p>' +
      '<div><button type="button" class="btn sm y">إي، أرسلوا لي</button><button type="button" class="btn sm ghost n">لا، شكرًا</button></div>');
    document.body.appendChild(bar);
    var done = function (on) { setNews(on).catch(function () {}).then(function () { bar.innerHTML = '<p>' + (on ? 'أبشر. بيوصلك الجديد على ' + esc(user.email) + '.' : 'على راحتك، وتقدر تفعّلها بعدين من "حسابي".') + '</p>'; setTimeout(function () { bar.remove(); }, 3500); account(); }); };
    bar.querySelector('.y').onclick = function () { done(true); };
    bar.querySelector('.n').onclick = function () { done(false); };
  }
  function onHeader(u) { Array.prototype.forEach.call(hbs, function (hb) { var sp = hb.querySelector(':scope > span'); if (sp) sp.textContent = u ? 'حسابي' : 'دخول'; hb.classList.toggle('in', !!u); hb.title = u ? (u.displayName || u.email || '') : 'تسجيل الدخول'; }); }

  function onUser(u) {
    user = u; items = {};
    if (u) localStorage.setItem(KEY, '1'); else localStorage.removeItem(KEY);
    lock(!u); if (!u && window.ALDESK) ALDESK.off();
    if (u && pendingCalc) { var pc = pendingCalc; pendingCalc = null; setTimeout(function () { pc.click(); }, 0); }
    onHeader(u);
    undecorate();
    ownerGate(u);
    if (!u) { account(); return; }
    var prof = { name: u.displayName || '', email: u.email || '', provider: (u.providerData[0] || {}).providerId || '', last: firebase.firestore.FieldValue.serverTimestamp() };
    if (u.metadata && u.metadata.creationTime) prof.since = new Date(u.metadata.creationTime);
    newsPref = undefined;
    db.collection('users').doc(u.uid).get().then(function (d) { var x = d.exists ? d.data() : {}; newsPref = x.news; alertsPref = x.alerts; })
      .catch(function () {}).then(function () { return db.collection('users').doc(u.uid).set(prof, { merge: true }); }).catch(function () {}).then(function () { if (user !== u) return; if (NEXT) setTimeout(function () { location.replace(NEXT); }, u.emailVerified ? 0 : 2500); else newsFlow(); }); // المهلة حتى تُرسل رسالة تأكيد البريد للحساب الجديد
    col().get().then(function (s) { s.forEach(function (d) { var x = d.data(); items[x.law + '#' + x.aid] = x; }); db.collection('users').doc(u.uid).set({ saved: s.size }, { merge: true }).catch(function () {}); }).catch(function () {}).then(function () { if (user !== u) return; decorate(); account(); deskOn(u); });
  }

  // ---- وضع المالك: بريد موثق تطابق بصمته SHA-256 إحدى بصمات owners في content/auth.json ----
  var OK = 'al_owner', ownerOn = false;
  function sha256(t) {
    if (!window.crypto || !crypto.subtle || !window.TextEncoder) return Promise.resolve('');
    return crypto.subtle.digest('SHA-256', new TextEncoder().encode(t)).then(function (b) { return Array.prototype.map.call(new Uint8Array(b), function (x) { return ('0' + x.toString(16)).slice(-2); }).join(''); });
  }
  function ownerGate(u) {
    var box = document.getElementById('al-owner');
    var deny = function () {
      ownerOn = false; document.documentElement.classList.remove('al-owner');
      if (window.ALOWNER && ALOWNER.off) ALOWNER.off();
      if (!box) return;
      box.innerHTML = '<section class="acc-card ow-deny"><h2>لوحة تحكم المالك</h2><p>' + (u ? 'هذا الحساب ليس من حسابات مالك الموقع.' : 'هذه الصفحة خاصة بمالك الموقع. سجّل الدخول بحساب المالك.') + '</p>' +
        (u ? '<button type="button" class="btn ghost">تسجيل الخروج</button>' : '<button type="button" class="btn">تسجيل الدخول</button>') + '</section>';
      box.querySelector('button').onclick = function () { if (u) auth.signOut(); else openModal('دخول المالك'); };
      if (u && u.email) sha256(u.email.trim().toLowerCase()).then(function (h) { if (h) box.querySelector('section').insertAdjacentHTML('beforeend', '<p class="ow-mu">إن كان هذا حسابك الآخر فأضف بصمته إلى حسابات المالك' + (u.emailVerified ? '' : ' (ويلزم أولًا تأكيد البريد)') + ':<br><code dir="ltr" style="word-break:break-all">' + h + '</code></p>'); });
    };
    if (!u || !u.email || !u.emailVerified || !(C.owners || []).length) { if (u) localStorage.removeItem(OK); return deny(); }
    sha256(u.email.trim().toLowerCase()).then(function (h) {
      if (!h || (C.owners || []).indexOf(h) < 0) { localStorage.removeItem(OK); return deny(); }
      ownerOn = true; localStorage.setItem(OK, '1'); document.documentElement.classList.add('al-owner');
      var go = function () { window.ALOWNER.init({ user: u, auth: auth, db: db, firebase: firebase, hash: h, cfg: C }); };
      if (window.ALOWNER) return go();
      var s = document.createElement('script'); s.src = '/static/owner.js?v=' + (C.ver || ''); s.onload = go; document.head.appendChild(s);
    });
  }

  function load(src) { return new Promise(function (ok, no) { var s = document.createElement('script'); s.src = base + src; s.onload = ok; s.onerror = no; document.head.appendChild(s); }); }
  load('firebase-app-compat.js').then(function () { return Promise.all([load('firebase-auth-compat.js'), load('firebase-firestore-compat.js')]); }).then(function () {
    firebase.initializeApp(C.firebase); auth = firebase.auth(); db = firebase.firestore(); auth.languageCode = 'ar';
    auth.onAuthStateChanged(onUser);
    // لصفحة طلب الخدمة (/static/request.js): نفس الاتصال ونافذة الدخول، دون مفاتيح إضافية
    window.ALCTX = { auth: auth, db: db, firebase: firebase, login: function () { openModal('سجّل دخولك عشان ترسل طلبك'); }, need: need };
    document.dispatchEvent(new Event('al-ready'));
    if (pending) openModal(pending);
  }).catch(function () { lock(false); }); // إن تعذر تحميل خدمة الدخول لا يُحجب النص
})();
