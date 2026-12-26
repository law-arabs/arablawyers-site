/* صفحة عميل المكتب (/client#<sid>.<key>): ملخص القضية الذي نشره المكتب. المفتاح في الرابط وحده ولا يُرسل إلى الخادم،
   ولا تُفتح إلا بالرابط وبالدخول بالبريد الذي سجّله المكتب معًا. ?demo=1 معاينة ببيانات افتراضية. */
(function () {
  'use strict';
  var U = window.DU, esc = U.esc, root = document.getElementById('app'), KEY = 'of_client', fb;
  function card(h) { root.innerHTML = '<div class="au" style="max-width:720px">' + h + '</div>'; return root; }
  function msg(t, p, x) { return card('<div class="c"><h1>' + t + '</h1><p>' + p + '</p>' + (x || '') + '</div>'); }
  function view(j, ok, on) {
    card('<p class="br0">' + esc(j.office || 'مكتب المحاماة') + '</p>' + U.clientHtml(j) + '<div class="ac"><button type="button" class="b g" data-ics>أضف الجلسات إلى تقويمك</button></div>' +
      (on ? '<section class="c" style="margin-top:16px"><label class="ck"><input type="checkbox" data-ok' + (ok ? ' checked' : '') + '><span>أوافق على استقبال رسائل بالبريد عند نشر مستجد وقبل مواعيد الجلسات. لا تُذكر في الرسالة تفاصيل القضية، ويمكنني إيقافها من هنا متى شئت.</span></label></section>' : '') +
      '<p class="em">ينشر هذا الملخص المكتبُ الذي يتولى قضيتك، وهو المسؤول عن محتواه. للسؤال أو التصحيح تواصل معه مباشرة.</p>' + (on ? '<p><button type="button" class="l" data-out>تسجيل الخروج</button></p>' : ''));
    root.querySelector('[data-ics]').onclick = function () { var a = j.events.filter(function (e) { return !e.x && U.days(e.d) >= 0; }); if (!a.length) return U.toast('لا توجد مواعيد قادمة.'); U.download('hearings.ics', U.ics(a.map(function (e) { return { id: e.id, n: e.t + ': ' + (e.n || j.title), d: e.d, h: e.h, p: e.p }; })), 'text/calendar'); };
    if (on) {
      root.querySelector('[data-ok]').onchange = function () { var c = this; on(c.checked).then(function () { U.toast(c.checked ? 'فُعّلت الرسائل' : 'أُوقفت الرسائل'); }, function () { c.checked = !c.checked; U.toast('تعذر الحفظ. حاول ثانية.'); }); };
      root.querySelector('[data-out]').onclick = function () { sessionStorage.removeItem(KEY); fb.auth.signOut(); };
    }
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
    try { j = await DW.dec(await DW.aes(DW.un64(k[1].replace(/-/g, '+').replace(/_/g, '/'))), d.data().d, 'portal/' + k[0]); } catch (e) { return msg('الرابط ناقص', 'افتح الرابط كاملًا كما أرسله مكتبك.'); }
    ref.update({ seen: fb.now() }).catch(function () {});
    view(j, d.data().ok, function (v) { return ref.update({ ok: v, seen: fb.now() }); });
  }
  if ('serviceWorker' in navigator && isSecureContext) navigator.serviceWorker.register('/sw.js').catch(function () {});
  if (/[?&]demo=1/.test(location.search)) return view({ office: 'مكتب افتراضي للمحاماة', title: 'مطالبة بثمن بضاعة (بيانات افتراضية)', no: '0000001', court: 'المحكمة التجارية', stage: 'الدرجة الأولى', msgs: [{ d: U.addD(U.today(), -3), t: 'قُدمت مذكرتنا في الموعد. نحتاج أصل محضر الاستلام قبل الجلسة.' }], events: [{ id: '1', t: 'جلسة', n: '', d: U.addD(U.today(), -20), h: '09:00', p: '', s: 'أُجلت لرد المدعى عليه', x: true }, { id: '2', t: 'جلسة', n: '', d: U.addD(U.today(), 2), h: '10:30', p: 'عن بُعد', s: 'جلسة لنظر المذكرات', x: false }], need: ['أصل محضر استلام البضاعة'] });
  var H = location.hash.match(/^#([\w-]+)\.([\w-]+)$/); if (H) { sessionStorage.setItem(KEY, H[1] + '.' + H[2]); history.replaceState(null, '', '/client'); }
  fb = DW.connect(); fb.auth.onAuthStateChanged(start);
  addEventListener('hashchange', function () { location.reload(); });
})();
