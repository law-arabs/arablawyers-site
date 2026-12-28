/* عامل الخدمة لموقع arablawyers.xyz (يُنسخ إلى /sw.js عند البناء، ويُستبدل __VER__ برقم إصدار الملفات).
   الصفحات: من الشبكة أولًا، والنسخة المحفوظة عند انقطاعها فقط، فلا يُعرض نص نظام قديم والاتصال قائم.
   لا تُحفظ صفحات الحساب والمالك والطلبات والإدارة (إلا هيكل /office بلا بيانات لمن فعّل القراءة دون إنترنت على جهازه)، ولا أي طلب إلى موقع آخر (Firebase والبريد وغيرهما).
   للإيقاف الكامل: يُستبدل المحتوى بما يحذف الذاكرة ويلغي التسجيل. */
var VER = '__VER__', PAGES = 'al-pages', STATIC = 'al-static-' + VER, MAX_PAGES = 60;
var CORE = ['/offline', '/static/style.css?v=' + VER, '/static/fx.js?v=' + VER, '/static/pwa.js?v=' + VER, '/static/fonts/cairo-arabic-400-normal.woff2', '/static/img/logo-104.png'];
var PRIVATE = /^\/(account|assistant|owner|request|admin|subscription|office|client)(\/|\.|$)/;

self.addEventListener('install', function (e) { e.waitUntil(caches.open(STATIC).then(function (c) { return c.addAll(CORE); }).then(function () { return self.skipWaiting(); })); });
self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (ks) { return Promise.all(ks.filter(function (k) { return k.indexOf('al-static-') === 0 && k !== STATIC; }).map(function (k) { return caches.delete(k); })); }).then(function () { return self.clients.claim(); }));
});
function trim(c) { return c.keys().then(function (k) { return k.length > MAX_PAGES ? c.delete(k[0]).then(function () { return trim(c); }) : 0; }); }
// هيكل برنامج المكتب (الصفحة وملفاتها، ولا بيانات فيها) لمن طلبه من الإعدادات: {office: 1} يحفظه، و{office: 0} يمحوه
var OFFICE = 'al-office';
function shell(res) {
  return res.text().then(function (h) {
    var a = (h.match(/\/static\/[^"' ]+\?v=\w+/g) || []).filter(function (x, i, y) { return y.indexOf(x) === i; });
    return caches.open(OFFICE).then(function (c) { return c.addAll(a.concat(['/office'])).then(function () { return c.keys(); }).then(function (k) { return Promise.all(k.filter(function (r) { var u = new URL(r.url); return u.pathname !== '/office' && a.indexOf(u.pathname + u.search) < 0; }).map(function (r) { return c.delete(r); })); }); });
  });
}
self.addEventListener('message', function (e) { if (!e.data || !('office' in e.data)) return; e.waitUntil(e.data.office ? fetch('/office').then(shell).catch(function () {}) : caches.delete(OFFICE)); });
self.addEventListener('fetch', function (e) {
  var r = e.request, u = new URL(r.url);
  if (r.mode === 'navigate' && u.origin === location.origin && u.pathname === '/office') {
    e.respondWith(fetch(r).then(function (res) { if (res.ok) e.waitUntil(caches.has(OFFICE).then(function (h) { return h ? fetch('/office').then(shell) : 0; }).catch(function () {})); return res; }).catch(function () { return caches.open(OFFICE).then(function (c) { return c.match('/office'); }).then(function (m) { return m || caches.match('/offline'); }); }));
    return;
  }
  if (r.method !== 'GET' || u.origin !== location.origin || PRIVATE.test(u.pathname) || r.headers.has('range')) return;
  if (r.mode === 'navigate') {
    var key = u.origin + u.pathname; // دون معاملات الرابط، فقد تحمل بيانات
    e.respondWith(fetch(r).then(function (res) {
      if (res.ok && !res.redirected && /text\/html/.test(res.headers.get('content-type') || '')) { var c = res.clone(); e.waitUntil(caches.open(PAGES).then(function (x) { return x.delete(key).then(function () { return x.put(key, c); }).then(function () { return trim(x); }); }).catch(function () {})); }
      return res;
    }).catch(function () { return caches.match(key).then(function (m) { return m || caches.match('/offline'); }); }));
    return;
  }
  // ملفات التصميم والبرمجة ذات رقم الإصدار والخطوط: من الذاكرة، لأن رابطها يتغير بتغيرها
  if (u.pathname.indexOf('/static/') === 0 && (u.search.indexOf('v=') > -1 || /\.woff2$/.test(u.pathname) || u.pathname === '/static/img/logo-104.png')) {
    e.respondWith(caches.match(r).then(function (m) { return m || fetch(r).then(function (res) { if (res.ok) { var c = res.clone(); e.waitUntil(caches.open(STATIC).then(function (x) { return x.put(r, c); }).catch(function () {})); } return res; }); }));
  }
});
