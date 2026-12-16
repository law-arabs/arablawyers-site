/* الحساب والتسجيل (Firebase Auth + Firestore): الدخول بـGoogle وفيسبوك والبريد، وحفظ المواد والملاحظات، وحجب اختياري لبقية النص — كبسولات قانونية */
(function () {
  'use strict';
  var C = window.ALAUTH; if (!C || !C.firebase || !C.firebase.apiKey) return;
  var V = '10.12.2', base = 'https://www.gstatic.com/firebasejs/' + V + '/';
  var law = document.querySelector('.law'), slug = law ? (law.getAttribute('data-law') || '') : '';
  var KEY = 'al_signed', user = null, db = null, auth = null, items = {};
  var gated = law ? law.querySelectorAll('.law-art.gated') : [];
  var $ = function (t, a, h) { var e = document.createElement(t); for (var k in (a || {})) e.setAttribute(k, a[k]); if (h != null) e.innerHTML = h; return e; };
  var esc = function (s) { return String(s || '').replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };

  // ---- الحجب: يُطبَّق فورًا ما لم يكن الزائر مسجلًا في هذا المتصفح، ثم يُصحَّح بعد التحقق ----
  var wall = null;
  function lock(on) {
    if (!gated.length) { lockTools(on); return; }
    document.documentElement.classList.toggle('al-locked', on);
    if (on && !wall) {
      wall = $('div', { 'class': 'al-wall' }, '<b>أكمل قراءة النظام مجانًا</b><p>سجّل دخولك بحساب Google أو ببريدك الإلكتروني لعرض بقية المواد، وحفظ ما يهمك منها وتدوين ملاحظاتك عليها.</p><button type="button" class="btn">تسجيل الدخول / إنشاء حساب</button>');
      wall.querySelector('button').onclick = openModal;
      gated[0].parentNode.insertBefore(wall, gated[0]);
      for (var e = wall.nextElementSibling; e; e = e.nextElementSibling) e.classList.add('al-after');
    }
    if (wall) wall.hidden = !on;
    lockTools(on);
  }
  // ---- حجب الأدوات والحاسبات (form.eos) لغير المسجلين ----
  var tools = C.tools ? document.querySelectorAll('form.eos') : [], twalls = [];
  function lockTools(on) {
    if (!tools.length) return;
    if (on && !twalls.length) Array.prototype.forEach.call(tools, function (f) {
      var w = $('div', { 'class': 'al-wall al-twall' }, '<b>استخدم الأداة مجانًا بعد تسجيل الدخول</b><p>سجّل دخولك بحساب Google أو ببريدك الإلكتروني لاستخدام هذه الأداة وبقية الحاسبات والأدوات في الموقع.</p><button type="button" class="btn">تسجيل الدخول / إنشاء حساب</button>');
      w.querySelector('button').onclick = openModal;
      f.parentNode.insertBefore(w, f); twalls.push(w);
    });
    Array.prototype.forEach.call(tools, function (f) { f.classList.toggle('al-hidden', on); });
    twalls.forEach(function (w) { w.hidden = !on; });
  }
  lock(!localStorage.getItem(KEY));

  // ---- زر الحساب في الرأس ----
  var hbs = document.querySelectorAll('a.acct');
  Array.prototype.forEach.call(hbs, function (h) { h.addEventListener('click', function (e) { if (!user) { e.preventDefault(); openModal(); } }); });

  // ---- نافذة الدخول ----
  var modal = null;
  function openModal() {
    if (!auth) { pending = true; return; }
    if (!modal) {
      modal = $('dialog', { 'class': 'al-modal', 'dir': 'rtl' },
        '<form method="dialog" class="x"><button aria-label="إغلاق">×</button></form><h2>الدخول إلى حسابك</h2>' +
        '<button type="button" class="al-p g" data-p="google">المتابعة بحساب Google</button>' +
        (C.facebook ? '<button type="button" class="al-p f" data-p="facebook">المتابعة بحساب فيسبوك</button>' : '') +
        '<p class="or">أو بالبريد الإلكتروني</p><form class="al-em"><input type="email" required placeholder="البريد الإلكتروني" autocomplete="email">' +
        '<input type="password" required minlength="8" placeholder="كلمة المرور (8 أحرف فأكثر)" autocomplete="current-password">' +
        '<div class="row"><button type="submit" class="btn" data-m="in">دخول</button><button type="submit" class="btn ghost" data-m="up">إنشاء حساب</button></div>' +
        '<a href="#" class="fp">نسيت كلمة المرور؟</a></form><p class="msg" aria-live="polite"></p>' +
        '<p class="pp">بالتسجيل توافق على <a href="/privacy">سياسة الخصوصية</a>. نحفظ اسمك وبريدك وما تحفظه من مواد وملاحظات فقط.</p>');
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
  function account() {
    var box = document.getElementById('al-account'); if (!box) return;
    if (!user) { box.innerHTML = '<p>سجّل دخولك لعرض المواد التي حفظتها وملاحظاتك.</p><button type="button" class="btn">تسجيل الدخول / إنشاء حساب</button>'; box.querySelector('button').onclick = openModal; return; }
    var list = Object.keys(items).map(function (k) { return items[k]; });
    var rows = list.length ? list.map(function (d) {
      return '<li><a href="/saudi-laws/' + encodeURIComponent(d.law) + '#' + esc(d.aid) + '"><b>' + esc(d.label) + '</b> — ' + esc(d.title) + '</a>' + (d.note ? '<p>' + esc(d.note).replace(/\n/g, '<br>') + '</p>' : '') + '</li>';
    }).join('') : '<li>لم تحفظ أي مادة بعد. افتح أي نظام من <a href="/saudi-laws/">مكتبة الأنظمة</a> واضغط «احفظ المادة».</li>';
    box.innerHTML = '<p class="who">مرحبًا ' + esc(user.displayName || user.email || '') + '</p><h2>المواد المحفوظة وملاحظاتك (' + list.length + ')</h2><ul class="al-list">' + rows + '</ul>' +
      '<p class="row"><button type="button" class="btn ghost out">تسجيل الخروج</button> <button type="button" class="btn ghost del">حذف حسابي وبياناتي</button></p>';
    box.querySelector('.out').onclick = function () { auth.signOut(); };
    box.querySelector('.del').onclick = function () {
      if (!window.confirm('سيُحذف حسابك وكل ما حفظته نهائيًا. هل تريد المتابعة؟')) return;
      col().get().then(function (s) { var b = db.batch(); s.forEach(function (d) { b.delete(d.ref); }); b.delete(db.collection('users').doc(user.uid)); return b.commit(); })
        .then(function () { return user.delete(); })
        .catch(function (e) { window.alert(e && e.code === 'auth/requires-recent-login' ? 'لأسباب أمنية سجّل الخروج ثم الدخول مجددًا، ثم أعد الحذف.' : 'تعذر الحذف، حاول مرة أخرى.'); });
    };
  }

  function onUser(u) {
    user = u; items = {};
    if (u) localStorage.setItem(KEY, '1'); else localStorage.removeItem(KEY);
    lock(!u);
    Array.prototype.forEach.call(hbs, function (hb) { var sp = hb.querySelector(':scope > span'); if (sp) sp.textContent = u ? 'حسابي' : 'دخول'; hb.classList.toggle('in', !!u); hb.title = u ? (u.displayName || u.email || '') : 'تسجيل الدخول'; });
    undecorate();
    if (!u) { account(); return; }
    db.collection('users').doc(u.uid).set({ name: u.displayName || '', email: u.email || '', provider: (u.providerData[0] || {}).providerId || '', last: firebase.firestore.FieldValue.serverTimestamp() }, { merge: true }).catch(function () {});
    col().get().then(function (s) { s.forEach(function (d) { var x = d.data(); items[x.law + '#' + x.aid] = x; }); }).catch(function () {}).then(function () { decorate(); account(); });
  }

  function load(src) { return new Promise(function (ok, no) { var s = document.createElement('script'); s.src = base + src; s.onload = ok; s.onerror = no; document.head.appendChild(s); }); }
  load('firebase-app-compat.js').then(function () { return Promise.all([load('firebase-auth-compat.js'), load('firebase-firestore-compat.js')]); }).then(function () {
    firebase.initializeApp(C.firebase); auth = firebase.auth(); db = firebase.firestore(); auth.languageCode = 'ar';
    auth.onAuthStateChanged(onUser);
    if (pending) openModal();
  }).catch(function () { lock(false); }); // إن تعذر تحميل خدمة الدخول لا يُحجب النص
})();
