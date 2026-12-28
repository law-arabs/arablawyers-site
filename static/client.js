/* صفحة عميل المكتب (/client#<sid>.<key>): ملخص القضية الذي نشره المكتب. المفتاح في الرابط وحده ولا يُرسل إلى الخادم،
   ولا تُفتح إلا بالرابط وبالدخول بالبريد الذي سجّله المكتب معًا. ?demo=1 معاينة ببيانات افتراضية. */
(function () {
  'use strict';
  var U = window.DU, esc = U.esc, root = document.getElementById('app'), KEY = 'of_client', fb;
  function card(h) { root.innerHTML = '<div class="au" style="max-width:720px">' + h + '</div>'; return root; }
  function msg(t, p, x) { return card('<div class="c"><h1>' + t + '</h1><p>' + p + '</p>' + (x || '') + '</div>'); }
  // o: {j الملخص، ok موافقة البريد، on حفظها، chat: {send, file, list}، demo}
  function view(o) {
    card('<p class="br0">' + esc(o.j.office || 'مكتب المحاماة') + '</p><div data-j></div><div class="ac"><button type="button" class="b g" data-ics>أضف الجلسات إلى تقويمك</button></div>' +
      '<section class="c" style="margin-top:16px"><h2>مراسلة المكتب</h2><div class="ch" data-l aria-live="polite"></div>' + (o.live ? '<form><textarea name="m" rows="3" maxlength="5000" aria-label="رسالتك إلى المكتب" placeholder="اكتب سؤالك أو ملاحظتك"></textarea><ul class="ls" data-fs></ul><div class="ac"><p class="er" role="alert"></p><button class="b">أرسل</button><button type="button" class="b g" data-at>أرفق مستندًا</button></div></form>' : '') + '<p class="em">تصل رسالتك إلى المكتب معمّاة، ولا يقرؤها غيره. وللأمر العاجل اتصل بالمكتب مباشرة.</p></section>' +
      (o.on ? '<section class="c" style="margin-top:16px"><label class="ck"><input type="checkbox" data-ok' + (o.ok ? ' checked' : '') + '><span>أوافق على استقبال رسائل بالبريد عند نشر مستجد أو وصول رد، وقبل مواعيد الجلسات. لا تُذكر في الرسالة تفاصيل القضية، ويمكنني إيقافها من هنا متى شئت.</span></label></section>' : '') +
      '<p class="em">ينشر هذا الملخص المكتبُ الذي يتولى قضيتك، وهو المسؤول عن محتواه.</p>' + (o.on ? '<p><button type="button" class="l" data-out>تسجيل الخروج</button></p>' : ''));
    var J = root.querySelector('[data-j]'), l = root.querySelector('[data-l]'), form = root.querySelector('form'), msgs = [], pick = [];
    async function open(f, b) { b.disabled = true; try { DF.show(f, await o.file(f)); } catch (e) { U.toast(e.say || 'ما قدرنا نفتح الملف. شيّك على الاتصال.'); } b.disabled = false; }
    function chip(f, a) { return '<button type="button" class="fc" ' + a + '><span>' + esc(f.n) + '</span><small>' + DF.size(f.s) + '</small></button>'; }
    var ui = {
      sum: function (j) { o.j = j; J.innerHTML = U.clientHtml(j); },
      msgs: function (a) { msgs = a; l.innerHTML = a.length ? a.map(function (m) { return '<div class="ms ' + (m.fr === 'c' ? 'o' : 'c') + '"><b>' + (m.fr === 'c' ? 'أنت' : 'المكتب') + '</b><p>' + esc(m.t) + '</p>' + (m.files || []).map(function (f, i) { return chip(f, 'data-m="' + m.id + '" data-n="' + i + '"'); }).join('') + '<small>' + esc(new Date(U.ms(m.at)).toLocaleString('ar-SA-u-ca-gregory-nu-latn', { dateStyle: 'medium', timeStyle: 'short' })) + '</small></div>'; }).join('') : '<p class="em">لا رسائل بعد.</p>'; l.scrollTop = l.scrollHeight; }
    };
    ui.sum(o.j); ui.msgs([]);
    J.onclick = function (e) { var b = e.target.closest('[data-jf]'), f = b && o.j.files[+b.dataset.jf]; if (f) open(f, b); };
    l.onclick = function (e) { var b = e.target.closest('[data-m]'); if (b) open(msgs.filter(function (m) { return m.id === b.dataset.m; })[0].files[+b.dataset.n], b); };
    root.querySelector('[data-ics]').onclick = function () { var j = o.j, a = j.events.filter(function (e) { return !e.x && U.days(e.d) >= 0; }); if (!a.length) return U.toast('لا توجد مواعيد قادمة.'); U.download('hearings.ics', U.ics(a.map(function (e) { return { id: e.id, n: e.t + ': ' + (e.n || j.title), d: e.d, h: e.h, p: e.p }; })), 'text/calendar'); };
    if (form) {
      var fs = form.querySelector('[data-fs]'), er = form.querySelector('.er'), draw = function () { fs.innerHTML = pick.map(function (f, i) { return '<li>' + esc(DF.clean(f.name)) + '<span class="m">' + DF.size(f.size) + ' <button type="button" class="b r s" data-no="' + i + '" aria-label="أزل الملف">×</button></span></li>'; }).join(''); };
      fs.onclick = function (e) { var b = e.target.closest('[data-no]'); if (b) { pick.splice(+b.dataset.no, 1); draw(); } };
      form.querySelector('[data-at]').onclick = function () { var i = document.createElement('input'); i.type = 'file'; i.multiple = true; i.accept = DF.accept; i.hidden = true; form.appendChild(i); i.onchange = function () { pick = pick.concat([].slice.call(i.files)).slice(0, 5); draw(); i.remove(); }; i.click(); };
      form.onsubmit = async function (e) {
        e.preventDefault(); var t = form.elements.m.value.trim(), b = form.querySelector('button.b:not([type=button])'); er.textContent = ''; if (!t && !pick.length) { er.textContent = 'اكتب رسالة أو أرفق مستندًا.'; return; } b.disabled = true;
        try { await o.send(t, pick, function (s) { er.textContent = s; }); form.reset(); pick = []; draw(); er.textContent = ''; U.toast('وصلت رسالتك إلى المكتب'); } catch (x) { er.textContent = x.say || (x.code === 'permission-denied' ? 'لم تُرسل. انتظر لحظات ثم أعد الإرسال، وإن تكرر فتواصل مع مكتبك.' : 'لم تُرسل. تحقق من الاتصال وحاول ثانية.'); } b.disabled = false;
      };
    }
    if (o.on) {
      root.querySelector('[data-ok]').onchange = function () { var c = this; o.on(c.checked).then(function () { U.toast(c.checked ? 'فُعّلت الرسائل' : 'أُوقفت الرسائل'); }, function () { c.checked = !c.checked; U.toast('تعذر الحفظ. حاول ثانية.'); }); };
      root.querySelector('[data-out]').onclick = function () { sessionStorage.removeItem(KEY); fb.auth.signOut(); };
    }
    return ui;
  }
  async function start(u) {
    var k = (sessionStorage.getItem(KEY) || '').split('.');
    if (k.length !== 2) return msg('افتح الرابط الذي أرسله مكتبك', 'تُفتح هذه الصفحة من الرابط الخاص الذي سلّمه لك مكتب المحاماة. وإن فتحته من قبل فافتحه من الرسالة نفسها.');
    if (!u) return msg('ادخل لمتابعة قضيتك', 'سجّل الدخول بالبريد الذي أعطيته لمكتب المحاماة. وإن لم يكن لك حساب فأنشئه بالبريد نفسه.', '<div class="ac"><a class="b" href="/account?next=/client">الدخول أو إنشاء حساب</a></div>');
    if (!u.emailVerified) {
      msg('أكّد بريدك أولًا', 'أرسلنا رسالة التأكيد إلى ' + esc(u.email) + '. افتح رابطها ثم عد إلى هنا.', '<div class="ac"><button type="button" class="b" data-l>أكّدتُه</button><button type="button" class="b g" data-r>أعد الإرسال</button></div>');
      root.querySelector('[data-r]').onclick = function () { u.sendEmailVerification().then(function () { U.toast('أُرسلت الرسالة'); }, function () { U.toast('تعذر الإرسال الآن. حاول بعد قليل.'); }); };
      root.querySelector('[data-l]').onclick = function () { u.reload().then(function () { return u.getIdToken(true); }).then(function () { if (u.emailVerified) start(u); else U.toast('لم يصل التأكيد بعد.'); }); }; return;
    }
    msg('جارٍ التحميل…', '');
    var ref = fb.db.collection('portal').doc(k[0]), d, j;
    try { d = await ref.get(); } catch (e) { if (e.code !== 'permission-denied') return msg('تعذر الاتصال', 'تحقق من الإنترنت ثم أعد تحميل الصفحة.'); }
    if (!d || !d.exists) { msg('لا يمكن فتح هذا الملخص', 'قد يكون المكتب أوقفه، أو سجّله ببريد غير ' + esc(u.email) + '. تواصل مع مكتبك.', '<div class="ac"><button type="button" class="b g" data-o>الدخول ببريد آخر</button></div>'); root.querySelector('[data-o]').onclick = function () { fb.auth.signOut(); }; return; }
    var key = await DW.aes(DW.un64(k[1].replace(/-/g, '+').replace(/_/g, '/'))), P = 'portal/' + k[0];
    try { j = await DW.dec(key, d.data().d, P); } catch (e) { return msg('الرابط ناقص', 'افتح الرابط كاملًا كما أرسله مكتبك.'); }
    ref.update({ seen: fb.now() }).catch(function () {});
    var x = { db: fb.db, now: fb.now, F: fb.F, oid: d.data().oid, uid: u.uid, sid: k[0] }, last = d.data().d;
    var ui = view({
      j: j, ok: d.data().ok, live: true, on: function (v) { return ref.update({ ok: v, seen: fb.now() }); }, file: function (f) { return DF.load(x, f); },
      send: async function (t, pick, say) {
        if (!navigator.onLine) throw { say: 'لا يوجد اتصال بالإنترنت.' }; var fs = [], id = DW.id(), rs = [], b = fb.db.batch();
        for (var p of pick) rs.push(await DF.read(p, true));
        try {
          for (var i = 0; i < rs.length; i++) fs.push(await DF.put(Object.assign({ on: function (q) { say('يُرفع المستند ' + (i + 1) + ' من ' + rs.length + ': ' + Math.round(q * 100) + '%'); } }, x), rs[i]));
          b.set(ref.collection('msgs').doc(id), { d: await DW.enc(key, Object.assign({ t: t }, fs.length ? { files: fs } : {}), P + '/m/' + id), fr: 'c', by: u.uid, at: fb.now() }); b.update(ref, { cm: fb.now(), seen: fb.now() }); await b.commit();
        } catch (e) { fs.forEach(function (f) { DF.drop(x, f).catch(function () {}); }); throw e; }
        fs.forEach(function (f) { DF.free(f.c); });
      }
    });
    ref.onSnapshot(async function (s) { var v = s.exists && s.data(); if (!v) return location.reload(); if (v.d !== last) { last = v.d; try { ui.sum(await DW.dec(key, v.d, P)); } catch (e) {} } }, function () { location.reload(); });
    ref.collection('msgs').onSnapshot(async function (q) { var a = []; for (var m of q.docs) { var y = m.data({ serverTimestamps: 'estimate' }); try { a.push(Object.assign(await DW.dec(key, y.d, P + '/m/' + m.id), { id: m.id, fr: y.fr, at: y.at })); } catch (e) {} } ui.msgs(a.sort(function (p, r) { return U.ms(p.at) - U.ms(r.at); })); }, function () {});
  }
  if ('serviceWorker' in navigator && isSecureContext) navigator.serviceWorker.register('/sw.js').catch(function () {});
  if (/[?&]demo=1/.test(location.search)) {
    var ms0 = [{ id: '1', fr: 'c', at: new Date(Date.now() - 1728e5), t: 'السلام عليكم، أرفقت صورة سند التسليم الذي وجدته لدينا. هل يكفي؟' }, { id: '2', fr: 'o', at: new Date(Date.now() - 1692e5), t: 'وعليكم السلام، وصل السند وحفظناه في ملف القضية. ويبقى أصل محضر الاستلام.' }], v = view({ live: true, file: function () { throw { say: 'الملفات متاحة في الصفحة الفعلية.' }; }, send: async function (t, p) { ms0.push({ id: 'x' + ms0.length, fr: 'c', at: new Date(), t: t || p[0].name }); v.msgs(ms0); }, j: { office: 'مكتب افتراضي للمحاماة', title: 'مطالبة بثمن بضاعة (بيانات افتراضية)', no: '0000001', court: 'المحكمة التجارية', stage: 'الدرجة الأولى', msgs: [{ d: U.addD(U.today(), -3), t: 'قُدمت مذكرتنا في الموعد. نحتاج أصل محضر الاستلام قبل الجلسة.' }], events: [{ id: '1', t: 'جلسة', n: '', d: U.addD(U.today(), -20), h: '09:00', p: '', s: 'أُجلت لرد المدعى عليه', x: true }, { id: '2', t: 'جلسة', n: '', d: U.addD(U.today(), 2), h: '10:30', p: 'عن بُعد', s: 'جلسة لنظر المذكرات', x: false }], need: ['أصل محضر استلام البضاعة'] } }); return v.msgs(ms0);
  }
  var H = location.hash.match(/^#([\w-]+)\.([\w-]+)$/); if (H) { sessionStorage.setItem(KEY, H[1] + '.' + H[2]); history.replaceState(null, '', '/client'); }
  fb = DW.connect(); fb.auth.onAuthStateChanged(start);
  addEventListener('hashchange', function () { location.reload(); });
})();
