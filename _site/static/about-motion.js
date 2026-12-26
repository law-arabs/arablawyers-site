// حركة صفحة «عن المحامي» بأسلوب العروض التقديمية. تُعطَّل مع تفضيل تقليل الحركة.
(function () {
  if (!('IntersectionObserver' in window) || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var d = document, root = d.documentElement;
  root.classList.add('am-on');
  // الصور العريضة: إطار ثابت والصورة تتحرك داخله ببطء
  d.querySelectorAll('.ab-fig > img').forEach(function (img) {
    var w = d.createElement('div'); w.className = 'ab-kb';
    img.parentNode.insertBefore(w, img); w.appendChild(img);
  });
  // تتابع العناصر داخل كل مجموعة
  var groups = ['.ab-bar', '.ab-cards', '.ab-grid', '.ab-tl', '.ab-steps', '.ab-ticks', '.ab-chips', '.ab-facts'];
  groups.forEach(function (g) {
    d.querySelectorAll(g).forEach(function (el) {
      Array.prototype.forEach.call(el.children, function (c, i) { c.classList.add('am-i'); c.style.setProperty('--d', Math.min(i, 12) * 90 + 'ms'); });
    });
  });
  var blocks = d.querySelectorAll('.profile-hero, .ab-row, .ab-fig, .ab-strip, .ab-deep, .ab-deep h3, .ab-cards, .ab-grid, .ab-tl, .ab-steps, .ab-ticks, .ab-chips, .ab-facts, .ab-bar');
  blocks.forEach(function (b) { b.classList.add('am'); });
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
  }, { threshold: 0.12, rootMargin: '0px 0px -6% 0px' });
  blocks.forEach(function (b) { io.observe(b); });
  // شريط تقدم القراءة ونقاط الأقسام كشرائح العرض
  var bar = d.createElement('div'); bar.className = 'am-prog'; d.body.appendChild(bar);
  var secs = Array.prototype.filter.call(d.querySelectorAll('.profile-hero, .ab-row, .ab-strip, .ab-deep'), function (s) { return s.offsetHeight > 120; });
  var nav = d.createElement('nav'); nav.className = 'am-dots'; nav.setAttribute('aria-label', 'أقسام الصفحة');
  secs.forEach(function (s, i) {
    var t = (s.querySelector('h1, h2') || {}).textContent || ('القسم ' + (i + 1));
    var a = d.createElement('button'); a.type = 'button'; a.title = t.trim(); a.setAttribute('aria-label', t.trim());
    a.onclick = function () { s.scrollIntoView({ behavior: 'smooth', block: 'start' }); };
    nav.appendChild(a);
  });
  d.body.appendChild(nav);
  var dots = nav.children, tick = false;
  function upd() {
    tick = false;
    var h = root.scrollHeight - innerHeight; bar.style.transform = 'scaleX(' + (h > 0 ? scrollY / h : 0) + ')';
    var cur = 0; secs.forEach(function (s, i) { if (s.getBoundingClientRect().top < innerHeight * 0.45) cur = i; });
    for (var i = 0; i < dots.length; i++) dots[i].classList.toggle('on', i === cur);
  }
  addEventListener('scroll', function () { if (!tick) { tick = true; requestAnimationFrame(upd); } }, { passive: true });
  upd();
})();
