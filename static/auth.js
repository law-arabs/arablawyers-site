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
      wall = $('div', { 'class': 'al-wall' }, '<b>أكمل قراءة النظام مجانًا</b><p>سجّل دخولك بحساب Google أو ببريدك الإلكتروني لعرض بقية المواد، وحفظ ما يهمك منها وتدوين ملاحظاتك عليها.</p><button type="button" class="btn">تسجيل الدخول / إنشاء حساب</button>');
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
    pendingCalc = b; openModal('سجّل دخولك مجانًا لعرض نتيجة الحساب');
  }, true);
  lock(!localStorage.getItem(KEY));

  // ---- زر الحساب في الرأس ----
  var hbs = document.querySelectorAll('a.acct');
  Array.prototype.forEach.call(hbs, function (h) { h.addEventListener('click', function (e) { if (!user) { e.preventDefault(); openModal(); } }); });

  // ---- نافذة الدخول ----
  var modal = null;
  function openModal(title) {
    if (typeof title !== 'string') title = '';
    if (!auth) { pending = true; return; }
    if (!modal) {
      modal = $('dialog', { 'class': 'al-modal', 'dir': 'rtl' },
        '<form method="dialog" class="x"><button aria-label="إغلاق">×</button></form><h2>الدخول إلى حسابك</h2>' +
        '<button type="button" class="al-p g" data-p="google">المتابعة بحساب Google</button>' +
        ((C.facebook || /[?&]fbtest=1/.test(location.search)) ? '<button type="button" class="al-p f" data-p="facebook">المتابعة بحساب فيسبوك</button>' : '') +
        '<p class="or">أو بالبريد الإلكتروني</p><form class="al-em"><input type="email" required placeholder="البريد الإلكتروني" autocomplete="email">' +
        '<input type="password" required minlength="8" placeholder="كلمة المرور (8 أحرف فأكثر)" autocomplete="current-password">' +
        '<div class="row"><button type="submit" class="btn" data-m="in">دخول</button><button type="submit" class="btn ghost" data-m="up">إنشاء حساب</button></div>' +
        '<a href="#" class="fp">نسيت كلمة المرور؟</a></form><p class="msg" aria-live="polite"></p>' +
        '<p class="pp">بالتسجيل توافق على <a href="/privacy">سياسة الخصوصية</a>. نحفظ اسمك وبريدك وما تحفظه من مواد وملاحظات فقط، وتصلك رسالة يومية بالجديد يمكنك إيقافها في أي وقت.</p>');
      document.body.appendChild(modal);
      var msg = modal.querySelector('.msg'), f = modal.querySelector('.al-em'), mode = 'in';
      var err = function (e) {
        var m = { 'auth/invalid-credential': 'البريد أو كلمة المرور غير صحيحة.', 'auth/wrong-password': 'كلمة المرور غير صحيحة.', 'auth/user-not-found': 'لا يوجد حساب بهذا البريد؛ اختر «إنشاء حساب».',
          'auth/email-already-in-use': 'هذا البريد مسجل؛ اختر «دخول».', 'auth/weak-password': 'كلمة المرور ضعيفة.', 'auth/popup-closed-by-user': 'أُغلقت نافذة الدخول.',
          'auth/account-exists-with-different-credential': 'هذا البريد مسجل بطريقة دخول أخرى؛ ادخل بها.', 'auth/too-many-requests': 'محاولات كثيرة؛ حاول بعد قليل.' }[e && e.code];
        msg.textContent = m || 'تعذر إكمال العملية، حاول مرة أخرى.';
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
      f.onsubmit = function (e) {
        e.preventDefault(); msg.textContent = '';
        var em = f.elements[0].value.trim(), pw = f.elements[1].value;
        (mode === 'up' ? auth.createUserWithEmailAndPassword(em, pw).then(function (r) { r.user.sendEmailVerification().catch(function () {}); }) : auth.signInWithEmailAndPassword(em, pw))
          .then(function () { modal.close(); }).catch(err);
      };
      modal.querySelector('.fp').onclick = function (e) {
        e.preventDefault(); var em = f.elements[0].value.trim();
        if (!em) { msg.textContent = 'اكتب بريدك أولًا.'; return; }
        auth.sendPasswordResetEmail(em).then(function () { msg.textContent = 'أرسلنا رابط إعادة التعيين إلى بريدك.'; }).catch(err);
      };
    }
    modal.querySelector('h2').textContent = title || 'الدخول إلى حسابك';
    modal.showModal ? modal.showModal() : modal.setAttribute('open', '');
  }
  var pending = false;

  // ---- حفظ المواد والملاحظات في صفحة النظام ----
  function col() { return db.collection('users').doc(user.uid).collection('items'); }
  function decorate() {
    if (!law) return;
    var title = (document.querySelector('h1') || {}).textContent || '';
    Array.prototype.forEach.call(law.querySelectorAll('.law-art'), function (a) {
      var h = a.querySelector('.ah'); if (!h || a.querySelector('.al-tools')) return;
      var id = slug + '#' + a.id, it = items[id];
      var t = $('div', { 'class': 'al-tools' }, '<button type="button" class="sv" aria-pressed="' + (!!it) + '">' + (it ? '★ محفوظة' : '☆ احفظ المادة') + '</button><button type="button" class="nt">✎ ملاحظة</button>' +
        '<div class="al-note"' + (it && it.note ? '' : ' hidden') + '><textarea rows="3" placeholder="ملاحظتك الخاصة على هذه المادة (لا يراها غيرك)">' + esc(it && it.note) + '</textarea><button type="button" class="btn">حفظ الملاحظة</button></div>');
      (a.querySelector('.ahd') || h).insertAdjacentElement('afterend', t);
      var sv = t.querySelector('.sv'), box = t.querySelector('.al-note'), ta = box.querySelector('textarea');
      var docId = encodeURIComponent(id).replace(/\./g, '%2E');
      var put = function (note) {
        var d = { law: slug, title: title, aid: a.id, label: (h.querySelector('a') || h).textContent, note: note || '', at: firebase.firestore.FieldValue.serverTimestamp() };
        return col().doc(docId).set(d).then(function () { items[id] = d; sv.textContent = '★ محفوظة'; sv.setAttribute('aria-pressed', 'true'); });
      };
      sv.onclick = function () {
        if (items[id]) col().doc(docId).delete().then(function () { delete items[id]; sv.textContent = '☆ احفظ المادة'; sv.setAttribute('aria-pressed', 'false'); });
        else put(ta.value);
      };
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
    ['/templates/', '📝', 'النماذج الإرشادية'], ['/bankruptcy/', '🏛', 'دليل الإفلاس'], ['/articles/', '💡', 'الكبسولات']];
  function fmtDate(v) { try { var d = v && v.toDate ? v.toDate() : (v ? new Date(v) : null); return d ? d.toLocaleDateString('ar-SA-u-ca-gregory', { year: 'numeric', month: 'long', day: 'numeric' }) : ''; } catch (e) { return ''; } }
  function lawUrl(s) { return '/saudi-laws/' + encodeURIComponent(s); }
  function recentHtml() {
    var r = recent(); if (!r.length) return '';
    return '<section class="acc-card"><h2>آخر ما تصفحته</h2><ul class="acc-recent">' + r.map(function (x) {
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
        '<li><b>📚 نصوص الأنظمة كاملة</b>كل مواد الأنظمة واللوائح دون حدّ.</li>' +
        '<li><b>🧮 نتائج الحاسبات</b>الحاسبة العمالية والمواريث وحاسبات الإفلاس.</li>' +
        '<li><b>★ مفضلتك</b>احفظ المواد التي تهمك وارجع إليها من أي جهاز.</li>' +
        '<li><b>✎ ملاحظاتك الخاصة</b>دوّن ملاحظتك على أي مادة، ولا يراها غيرك.</li></ul>' +
        '<button type="button" class="btn">تسجيل الدخول / إنشاء حساب</button><p class="acc-small">الدخول بحساب Google أو ببريدك الإلكتروني. اطلع على <a href="/privacy">سياسة الخصوصية</a>.</p></section>' +
        recentHtml() + quickHtml();
      box.querySelector('.acc-hero button').onclick = function () { openModal(); }; return;
    }
    var list = Object.keys(items).map(function (k) { return items[k]; });
    var notes = list.filter(function (d) { return d.note; }).length;
    var laws = {}; list.forEach(function (d) { (laws[d.law] = laws[d.law] || { t: d.title, a: [] }).a.push(d); });
    var lawKeys = Object.keys(laws);
    var pid = (user.providerData[0] || {}).providerId || '';
    var name = user.displayName || (user.email || '').split('@')[0];
    var av = user.photoURL ? '<img src="' + esc(user.photoURL) + '" alt="" referrerpolicy="no-referrer">' : '<span>' + esc((name || '؟').trim().charAt(0)) + '</span>';
    var verify = (pid === 'password' && !user.emailVerified) ? '<p class="acc-warn">لم يُؤكَّد بريدك بعد. <button type="button" class="lnk vr">أعد إرسال رسالة التأكيد</button></p>' : '';
    var groups = lawKeys.length ? lawKeys.map(function (k) {
      var g = laws[k];
      g.a.sort(function (x, y) { return (parseInt(String(x.aid).replace(/\D/g, ''), 10) || 0) - (parseInt(String(y.aid).replace(/\D/g, ''), 10) || 0); });
      return '<details class="acc-law" open data-q="' + esc((g.t + ' ' + g.a.map(function (d) { return d.label + ' ' + (d.note || ''); }).join(' ')).toLowerCase()) + '"><summary><a href="' + lawUrl(k) + '">' + esc(g.t) + '</a><em>' + g.a.length + '</em></summary><ul>' +
        g.a.map(function (d) {
          return '<li data-id="' + esc(d.law + '#' + d.aid) + '"><div class="h"><a href="' + lawUrl(d.law) + '#' + esc(d.aid) + '">' + esc(d.label) + '</a>' +
            '<span class="ops"><button type="button" class="lnk en">' + (d.note ? 'تعديل الملاحظة' : 'إضافة ملاحظة') + '</button><button type="button" class="lnk rm">إزالة</button></span></div>' +
            (d.note ? '<p class="nt">' + esc(d.note).replace(/\n/g, '<br>') + '</p>' : '') +
            '<div class="ed" hidden><textarea rows="3">' + esc(d.note) + '</textarea><button type="button" class="btn sm">حفظ</button></div></li>';
        }).join('') + '</ul></details>';
    }).join('') : '<p class="acc-empty">لم تحفظ أي مادة بعد. افتح أي نظام من <a href="/saudi-laws/">مكتبة الأنظمة</a> واضغط «☆ احفظ المادة» أسفل عنوانها.</p>';
    box.innerHTML =
      '<section class="acc-prof"><div class="av">' + av + '</div><div class="who"><b>' + esc(name) + '</b><small>' + esc(user.email || '') + '</small>' +
      '<small>الدخول عبر ' + esc(PROV[pid] || pid) + (user.metadata && user.metadata.creationTime ? ' · عضو منذ ' + esc(fmtDate(user.metadata.creationTime)) : '') + '</small></div>' +
      '<button type="button" class="btn ghost out">تسجيل الخروج</button></section>' + verify +
      '<div class="acc-stats"><div><b>' + list.length + '</b>مادة محفوظة</div><div><b>' + notes + '</b>ملاحظة</div><div><b>' + lawKeys.length + '</b>نظامًا</div></div>' +
      '<section class="acc-card"><div class="acc-hd"><h2>المواد المحفوظة وملاحظاتك</h2>' + (list.length > 3 ? '<input type="search" class="acc-q" placeholder="ابحث في محفوظاتك…" aria-label="ابحث في محفوظاتك">' : '') + '</div>' + groups + '</section>' +
      recentHtml() + quickHtml() +
      '<section class="acc-card"><h2>إعدادات الحساب</h2><div class="acc-set">' +
      (NEWS !== 'off' ? '<label class="acc-nw"><input type="checkbox" class="nw"' + (newsOn() ? ' checked' : '') + '> أرسلوا إلى بريدي الجديد من الأنظمة واللوائح والأوامر والقرارات والكبسولات (رسالة واحدة في اليوم عند وجود جديد)</label>' : '') +
      '<label>الاسم الظاهر<span><input type="text" class="nm" maxlength="60" value="' + esc(user.displayName || '') + '"><button type="button" class="btn sm sn">حفظ</button></span></label>' +
      (pid === 'password' ? '<p><button type="button" class="lnk pw">تغيير كلمة المرور</button> (نرسل رابط التغيير إلى بريدك)</p>' : '') +
      '<p><button type="button" class="lnk ex">تنزيل نسخة من بياناتي</button> (ملف JSON بمحفوظاتك وملاحظاتك)</p>' +
      '<p><button type="button" class="lnk danger del">حذف حسابي وبياناتي نهائيًا</button></p><p class="acc-msg" aria-live="polite"></p></div></section>';
    var amsg = box.querySelector('.acc-msg'), say = function (t) { amsg.textContent = t; };
    box.querySelector('.out').onclick = function () { auth.signOut(); };
    var nw = box.querySelector('.nw'); if (nw) nw.onchange = function () { setNews(nw.checked).then(function () { say(nw.checked ? 'سيصلك الجديد على بريدك.' : 'أوقفنا رسائل البريد.'); }).catch(function () { nw.checked = !nw.checked; say('تعذر الحفظ، حاول مرة أخرى.'); }); };
    var vr = box.querySelector('.vr'); if (vr) vr.onclick = function () { user.sendEmailVerification().then(function () { vr.parentNode.textContent = 'أرسلنا رسالة التأكيد إلى بريدك.'; }).catch(function () { vr.parentNode.textContent = 'تعذر الإرسال الآن، حاول لاحقًا.'; }); };
    var q = box.querySelector('.acc-q'); if (q) q.oninput = function () { var v = q.value.trim().toLowerCase(); Array.prototype.forEach.call(box.querySelectorAll('.acc-law'), function (d) { d.hidden = v && d.getAttribute('data-q').indexOf(v) < 0; }); };
    Array.prototype.forEach.call(box.querySelectorAll('.acc-law li'), function (li) {
      var id = li.getAttribute('data-id'), d = items[id], docId = encodeURIComponent(id).replace(/\./g, '%2E'), ed = li.querySelector('.ed');
      li.querySelector('.en').onclick = function () { ed.hidden = !ed.hidden; if (!ed.hidden) ed.querySelector('textarea').focus(); };
      ed.querySelector('.btn').onclick = function () { var n = ed.querySelector('textarea').value; col().doc(docId).update({ note: n }).then(function () { d.note = n; account(); }).catch(function () { say('تعذر حفظ الملاحظة.'); }); };
      li.querySelector('.rm').onclick = function () { col().doc(docId).delete().then(function () { delete items[id]; account(); }).catch(function () { say('تعذرت الإزالة.'); }); };
    });
    box.querySelector('.sn').onclick = function () { var n = box.querySelector('.nm').value.trim(); user.updateProfile({ displayName: n }).then(function () { db.collection('users').doc(user.uid).set({ name: n }, { merge: true }).catch(function () {}); onHeader(user); account(); }).catch(function () { say('تعذر حفظ الاسم.'); }); };
    var pw = box.querySelector('.pw'); if (pw) pw.onclick = function () { auth.sendPasswordResetEmail(user.email).then(function () { say('أرسلنا رابط تغيير كلمة المرور إلى بريدك.'); }).catch(function () { say('تعذر الإرسال الآن.'); }); };
    box.querySelector('.ex').onclick = function () {
      var data = { name: user.displayName || '', email: user.email || '', provider: pid, exported: new Date().toISOString(), items: list.map(function (d) { return { law: d.law, title: d.title, article: d.label, anchor: d.aid, note: d.note || '' }; }) };
      var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })); a.download = 'arablawyers-my-data.json'; document.body.appendChild(a); a.click(); a.remove();
    };
    box.querySelector('.del').onclick = function () {
      if (!window.confirm('سيُحذف حسابك وكل ما حفظته نهائيًا. هل تريد المتابعة؟')) return;
      col().get().then(function (s) { var b = db.batch(); s.forEach(function (d) { b.delete(d.ref); }); b.delete(db.collection('users').doc(user.uid)); return b.commit(); })
        .then(function () { return user.delete(); })
        .catch(function (e) { say(e && e.code === 'auth/requires-recent-login' ? 'لأسباب أمنية سجّل الخروج ثم الدخول مجددًا، ثم أعد الحذف.' : 'تعذر الحذف، حاول مرة أخرى.'); });
    };
  }
  // ---- النشرة البريدية ----
  function newsOn() { return NEWS === 'all' ? newsPref !== false : newsPref === true; }
  function setNews(on) {
    return db.collection('users').doc(user.uid).set({ news: !!on, newsAt: firebase.firestore.FieldValue.serverTimestamp() }, { merge: true })
      .then(function () { newsPref = !!on; try { localStorage.setItem(NK, '1'); } catch (e) {} });
  }
  var unsub = /[?&]unsub=1/.test(location.search) && !!document.getElementById('al-account');
  if (unsub && !localStorage.getItem(KEY)) setTimeout(function () { openModal('سجّل دخولك لإيقاف رسائل البريد'); }, 0);
  function newsFlow() {
    if (NEWS === 'off' || !user) return;
    if (unsub) {
      unsub = false;
      setNews(false).then(function () { account(); var m = document.querySelector('.acc-msg'); if (m) m.textContent = 'أوقفنا رسائل البريد. يمكنك إعادة تفعيلها من هنا متى شئت.'; var b = document.querySelector('.acc-nw'); if (b) b.scrollIntoView({ block: 'center' }); }).catch(function () {});
      return;
    }
    account();
    if (NEWS !== 'optin' || newsPref !== undefined || !user.email || localStorage.getItem(NK) || document.querySelector('.al-nbar')) return;
    var bar = $('div', { 'class': 'al-nbar', 'role': 'region', 'aria-label': 'النشرة البريدية', 'dir': 'rtl' },
      '<p><b>📬 يصلك الجديد على بريدك؟</b> الأنظمة واللوائح الجديدة والأوامر والقرارات والكبسولات، في رسالة واحدة يوميًا عند وجود جديد، ويمكنك الإيقاف في أي وقت.</p>' +
      '<div><button type="button" class="btn sm y">نعم، أرسلوا لي</button><button type="button" class="btn sm ghost n">لا، شكرًا</button></div>');
    document.body.appendChild(bar);
    var done = function (on) { setNews(on).catch(function () {}).then(function () { bar.innerHTML = '<p>' + (on ? 'تم. سيصلك الجديد على ' + esc(user.email) + '.' : 'حسنًا، ويمكنك التفعيل لاحقًا من «حسابي».') + '</p>'; setTimeout(function () { bar.remove(); }, 3500); account(); }); };
    bar.querySelector('.y').onclick = function () { done(true); };
    bar.querySelector('.n').onclick = function () { done(false); };
  }
  function onHeader(u) { Array.prototype.forEach.call(hbs, function (hb) { var sp = hb.querySelector(':scope > span'); if (sp) sp.textContent = u ? 'حسابي' : 'دخول'; hb.classList.toggle('in', !!u); hb.title = u ? (u.displayName || u.email || '') : 'تسجيل الدخول'; }); }

  function onUser(u) {
    user = u; items = {};
    if (u) localStorage.setItem(KEY, '1'); else localStorage.removeItem(KEY);
    lock(!u);
    if (u && pendingCalc) { var pc = pendingCalc; pendingCalc = null; setTimeout(function () { pc.click(); }, 0); }
    onHeader(u);
    undecorate();
    ownerGate(u);
    if (!u) { account(); return; }
    var prof = { name: u.displayName || '', email: u.email || '', provider: (u.providerData[0] || {}).providerId || '', last: firebase.firestore.FieldValue.serverTimestamp() };
    if (u.metadata && u.metadata.creationTime) prof.since = new Date(u.metadata.creationTime);
    newsPref = undefined;
    db.collection('users').doc(u.uid).get().then(function (d) { var x = d.exists ? d.data() : {}; newsPref = x.news; })
      .catch(function () {}).then(function () { return db.collection('users').doc(u.uid).set(prof, { merge: true }); }).catch(function () {}).then(function () { if (user === u) newsFlow(); });
    col().get().then(function (s) { s.forEach(function (d) { var x = d.data(); items[x.law + '#' + x.aid] = x; }); db.collection('users').doc(u.uid).set({ saved: s.size }, { merge: true }).catch(function () {}); }).catch(function () {}).then(function () { decorate(); account(); });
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
    window.ALCTX = { auth: auth, db: db, firebase: firebase, login: function () { openModal('سجّل الدخول لإرسال طلبك'); } };
    document.dispatchEvent(new Event('al-ready'));
    if (pending) openModal();
  }).catch(function () { lock(false); }); // إن تعذر تحميل خدمة الدخول لا يُحجب النص
})();
