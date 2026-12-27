/* زر دردشة خدمة العملاء الثابت في كل الصفحات. لا يحمّل شيئًا آخر قبل الضغط عليه. النافذة في static/support-ui.js، والشرح في docs/SUPPORT.md. — الطلحي للمحاماة */
(function () {
  'use strict';
  var me = document.currentScript, V = (/[?&]v=(\w+)/.exec(me && me.src) || [])[1] || '';
  if (/translate\.goog$/.test(location.hostname) || /^\/(owner|admin)(\/|\.|$)/.test(location.pathname) || document.querySelector('.sc-btn')) return;
  // الواجهة: مثلث المحكمة وأعمدتها داخل فقاعة حديث. والأعمدة الثلاثة هي نفسها علامة الكتابة في النافذة
  var MARK = '<svg class="sc-mark" viewBox="0 0 48 48" aria-hidden="true"><path class="sc-bub" d="M24 4C12.4 4 3 11.8 3 21.6c0 5.7 3.2 10.7 8.2 13.9L9.5 44l9.2-5.3c1.7.3 3.5.5 5.3.5 11.6 0 21-7.8 21-17.6S35.6 4 24 4z"/><path class="sc-ped" d="M24 10.5 36 17.2H12z"/><g class="sc-col"><rect x="14.5" y="19.5" width="4" height="9" rx="1"/><rect x="22" y="19.5" width="4" height="9" rx="1"/><rect x="29.5" y="19.5" width="4" height="9" rx="1"/></g><rect class="sc-ped" x="12" y="30.3" width="24" height="2.6" rx="1"/></svg>';
  var b = document.createElement('button'), ui = null, wait = null;
  b.type = 'button'; b.className = 'sc-btn'; b.setAttribute('aria-haspopup', 'dialog'); b.setAttribute('aria-expanded', 'false');
  b.innerHTML = MARK + '<span>خدمة العملاء</span>';
  document.body.appendChild(b);
  function js(f) { return new Promise(function (ok, no) { var s = document.createElement('script'); s.src = '/static/' + f + '?v=' + V; s.onload = ok; s.onerror = no; document.head.appendChild(s); }); }
  function css(f) { return new Promise(function (ok) { var l = document.createElement('link'); l.rel = 'stylesheet'; l.href = '/static/' + f + '?v=' + V; l.onload = l.onerror = ok; document.head.appendChild(l); }); }
  function open(ask) {
    if (ui) return ui.open(ask);
    b.classList.add('sc-load');
    wait = wait || Promise.all([css('support.css'), js('support-core.js'), js('support-ui.js')]).then(function () { ui = window.ALSUPPORT({ v: V, btn: b, mark: MARK }); return ui.open(ask); });
    return wait.then(function () { b.classList.remove('sc-load'); }, function () {
      wait = ui = null; b.classList.remove('sc-load'); b.querySelector('span').textContent = 'تعذر الفتح، حاول مجددًا';
    });
  }
  b.onclick = function () { if (ui && ui.shown()) ui.close(); else open(); };
  // روابط وأزرار تفتح الدردشة من أي صفحة: data-support، وقيمته (إن وُجدت) معرّف جواب
  Array.prototype.forEach.call(document.querySelectorAll('[data-support]'), function (x) { x.hidden = false; });
  document.addEventListener('click', function (e) { var x = e.target.closest && e.target.closest('[data-support]'); if (x) { e.preventDefault(); open(x.getAttribute('data-support')); } });
  // تستمر المحادثة المفتوحة عند الانتقال بين الصفحات على الشاشات الواسعة
  try { if (sessionStorage.getItem('al_sc_open') === '1' && matchMedia('(min-width:900px)').matches) open(null); } catch (x) {}
})();
