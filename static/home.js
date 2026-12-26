/* اختيار المسار في الصفحة الرئيسية: يعرض أقسامه ورسالة الاشتراك، ويحفظ الاختيار على الجهاز وحده (al_path)، ويبقى زر الرجوع عاملًا.
   بلا هذا الملف تعمل الروابط نفسها انتقالًا داخل الصفحة. */
(function () {
  'use strict';
  var d = document, h = d.documentElement, K = /^(lawyers|clients|research)$/;
  function mark(p) {
    Array.prototype.forEach.call(d.querySelectorAll('.pk-d'), function (a) { if (a.dataset.path === p) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); });
  }
  function show(p, go) {
    if (!K.test(p)) return;
    h.classList.remove('pk-mv'); void h.offsetWidth;
    h.setAttribute('data-path', p); mark(p);
    try { localStorage.setItem('al_path', p); } catch (e) {}
    if (!go) return;
    h.classList.add('pk-mv');
    var still = matchMedia('(prefers-reduced-motion:reduce)').matches, t = d.getElementById(p + '-t');
    // التركيز على عنوان المسار، فيقرؤه قارئ الشاشة ويكمل منه مستعمل لوحة المفاتيح
    t.focus({ preventScroll: true });
    d.getElementById(p).scrollIntoView({ behavior: still ? 'auto' : 'smooth', block: 'start' });
  }
  d.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[data-path]');
    if (!a || e.ctrlKey || e.metaKey || e.shiftKey || e.button) return;
    e.preventDefault();
    if (location.hash !== '#' + a.dataset.path) history.pushState(null, '', '#' + a.dataset.path);
    show(a.dataset.path, true);
  });
  addEventListener('popstate', function () { var p = location.hash.slice(1); if (K.test(p)) show(p, true); else if (!p) { h.removeAttribute('data-path'); mark(''); scrollTo({ top: 0, behavior: 'instant' }); } });
  mark(h.getAttribute('data-path') || '');
  if (K.test(location.hash.slice(1))) requestAnimationFrame(function () { d.getElementById(location.hash.slice(1)).scrollIntoView({ block: 'start' }); });
})();
