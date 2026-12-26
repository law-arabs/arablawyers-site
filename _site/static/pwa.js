/* تثبيت الموقع على الجوال والحاسب: تسجيل عامل الخدمة (/sw.js)، وزر «ثبّت الموقع» في التذييل وصفحة الحساب، وشريط انقطاع الاتصال. */
(function () {
  'use strict';
  if (!('serviceWorker' in navigator) || !isSecureContext || /translate\.goog$/.test(location.hostname)) return;
  addEventListener('load', function () { navigator.serviceWorker.register('/sw.js').catch(function () {}); });
  var ask = null, app = matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
  var ios = /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  function btns(on) { Array.prototype.forEach.call(document.querySelectorAll('.pwa-i'), function (b) { b.hidden = !on; }); }
  if (app) return offline();
  if (ios) btns(true);
  addEventListener('beforeinstallprompt', function (e) { e.preventDefault(); ask = e; btns(true); });
  addEventListener('appinstalled', function () { ask = null; btns(false); });
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('.pwa-i'); if (!b) return;
    if (ask) { ask.prompt(); ask.userChoice.then(function () { ask = null; btns(false); }); return; }
    if (!ios) return;
    var d = document.createElement('dialog'); d.className = 'al-modal'; d.setAttribute('dir', 'rtl');
    d.innerHTML = '<form method="dialog" class="x"><button aria-label="إغلاق">×</button></form><h2>ثبّت الموقع على جهازك</h2><ol><li>اضغط زر المشاركة في المتصفح.</li><li>اختر «إضافة إلى الشاشة الرئيسية».</li><li>اضغط «إضافة».</li></ol>';
    document.body.appendChild(d); d.addEventListener('close', function () { d.remove(); }); d.showModal();
  });
  offline();
  function offline() {
    var bar = null;
    function set() {
      if (navigator.onLine) { if (bar) { bar.remove(); bar = null; } return; }
      if (bar) return; bar = document.createElement('div'); bar.className = 'pwa-off'; bar.setAttribute('role', 'status');
      bar.textContent = 'أنت غير متصل. الصفحات المعروضة نسخ محفوظة من آخر زيارة، فتحقق من النص عند عودة الاتصال.'; document.body.appendChild(bar);
    }
    addEventListener('online', set); addEventListener('offline', set); set();
  }
})();
